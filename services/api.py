"""Loopback application. API tokens are mapped to identities on the server."""

import asyncio
import json
import os
import re
from contextlib import contextmanager

import psycopg
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, ConfigDict, Field

from services import sessions
from services.policy import MISSING, answer

app = FastAPI(title="CareOps 360", version="0.5-dev")
app.include_router(sessions.router)
REPORTS = {
    "dashboard": {"operations", "analyst"},
    "claims": {"finance"},
    "revenue": {"finance"},
    "labs": {"operations", "analyst"},
    "inventory": {"operations", "analyst"},
    "data-quality": {"analyst"},
    "forecasts/admissions": {"operations", "analyst"},
}


@app.exception_handler(RequestValidationError)
async def invalid_input(request, exc):
    return JSONResponse(status_code=422, content={"detail": "Invalid request"})


def identity(request: Request, authorization: str = Header(default="")):
    if request.query_params:
        raise HTTPException(400, "Unexpected filter")
    if not authorization:
        return sessions.authenticate(request)
    if request.headers.get("origin") or sessions.COOKIE in request.cookies:
        raise HTTPException(403)
    scheme, _, token = authorization.partition(" ")
    accounts = json.loads(os.environ.get("CAREOPS_ACCOUNTS", "{}"))
    if scheme != "Bearer" or len(token) < 24 or token not in accounts:
        raise HTTPException(401, "Sign in required")
    actor, site, role = accounts[token]
    if not re.fullmatch(r"H(0[1-9]|10)", site):
        raise HTTPException(403)
    return actor, site, role


AUTH = Depends(identity)


def require(user, roles, site=None):
    if user[2] not in roles or (site is not None and site != user[1]):
        raise HTTPException(403, "Access denied")
    return user[1]


@contextmanager
def connection():
    try:
        with psycopg.connect(
            os.environ["CAREOPS_APP_DSN"], connect_timeout=4, autocommit=True
        ) as db:
            yield db
    except (psycopg.Error, KeyError) as err:
        raise HTTPException(503, "Data service unavailable") from err


@app.middleware("http")
async def private(request: Request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = (
        "no-store, no-transform" if request.url.path == "/v1/live/events" else "no-store"
    )
    return response


def report(section):
    def read(user=AUTH):
        site = require(user, REPORTS[section])
        with connection() as db:
            row = db.execute(
                """SELECT release_id,published,body FROM co.reports WHERE site=%s AND section=%s
             ORDER BY published DESC,release_id DESC LIMIT 1""",
                (site, section),
            ).fetchone()
            if not row:
                raise HTTPException(404, "No released data")
            return {"site": site, "release": row[0], "published": row[1], "data": row[2]}

    read.__name__ = "read_" + section.replace("/", "_").replace("-", "_")
    return read


for section in REPORTS:
    app.get("/v1/" + section)(report(section))


def census(db, site):
    row = db.execute(
        """SELECT seq,occupied,staffed,recorded,now()-recorded>interval '5 minutes'
    FROM co.changes WHERE site=%s ORDER BY seq DESC LIMIT 1""",
        (site,),
    ).fetchone()
    if not row:
        raise HTTPException(503, "No census")
    return {
        "site": site,
        "seq": row[0],
        "occupied": row[1],
        "staffed": row[2],
        "free": row[2] - row[1],
        "as_of": row[3],
        "stale": row[4],
    }


@app.get("/v1/hospitals/{id}/capacity")
def capacity(id: str, user=AUTH):
    site = require(user, {"operations"}, id)
    with connection() as db:
        return census(db, site)


@app.get("/v1/alerts")
def alerts(user=AUTH):
    site = require(user, {"operations"})
    with connection() as db:
        return [
            dict(
                zip(
                    ("id", "kind", "opened", "delivered", "actor", "acknowledged", "resolved"),
                    row,
                    strict=True,
                )
            )
            for row in db.execute(
                "SELECT id,kind,opened,delivered,actor,acknowledged,resolved FROM co.alerts WHERE site=%s ORDER BY id DESC LIMIT 100",
                (site,),
            )
        ]


@app.post("/v1/alerts/{id}/acknowledge")
def acknowledge(id: int, user=AUTH):
    site = require(user, {"operations"})
    with connection() as db:
        row = db.execute(
            """UPDATE co.alerts SET actor=%s,acknowledged=now()
        WHERE site=%s AND id=%s AND acknowledged IS NULL RETURNING actor,acknowledged""",
            (user[0], site, id),
        ).fetchone()
        if not row:
            row = db.execute(
                "SELECT actor,acknowledged FROM co.alerts WHERE site=%s AND id=%s",
                (site, id),
            ).fetchone()
        if not row:
            raise HTTPException(404)
        return {"actor": row[0], "at": row[1]}


def changes(site, after):
    with connection() as db:
        return db.execute(
            """SELECT seq,occupied,staffed,recorded FROM co.changes
        WHERE site=%s AND seq>%s ORDER BY seq LIMIT 100""",
            (site, after),
        ).fetchall()


@app.get("/v1/live/events")
async def events(request: Request, last_event_id: int = Header(default=0, ge=0), user=AUTH):
    site = require(user, {"operations"})

    async def stream():
        cursor = last_event_id
        while not await request.is_disconnected():
            if sessions.COOKIE in request.cookies and not sessions.valid(
                request.cookies[sessions.COOKIE]
            ):
                return
            rows = await asyncio.to_thread(changes, site, cursor)
            for seq, occupied, staffed, recorded in rows:
                data = json.dumps(
                    jsonable_encoder(
                        {
                            "site": site,
                            "occupied": occupied,
                            "staffed": staffed,
                            "free": staffed - occupied,
                            "as_of": recorded,
                        }
                    )
                )
                yield f"id: {seq}\ndata: {data}\n\n"
                cursor = seq
            if not rows:
                yield ": heartbeat\n\n"
                await asyncio.sleep(0.35)

    return StreamingResponse(stream(), media_type="text/event-stream")


class Question(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: str = Field(min_length=3, max_length=500)


@app.post("/v1/assistant/ask")
def ask(body: Question, user=AUTH):
    site = require(user, {"operations", "policy_reader"})
    q = body.question
    if any(s != site for s in re.findall(r"\bH\d\d\b", q.upper())):
        raise HTTPException(403)
    numeric = bool(re.search(r"\b(free|available|how many|count)\b", q, re.IGNORECASE))
    if os.getenv("CAREOPS_LOCAL_NETWORK") == "1":
        numeric = bool(
            re.search(r"\b(beds?|occupancy|census)\b", q, re.IGNORECASE)
            and re.search(
                r"\b(how many|free|available|count|occupied|current|now|today|vacant|census)\b",
                q,
                re.IGNORECASE,
            )
        )
    if numeric:
        require(user, {"operations"})
    with connection() as db:
        result = {}
        if numeric:
            result["capacity"] = census(db, site)
        if not numeric or re.search(
            r"\b(review\w*|acknowledge\w*|policy|procedure)\b", q, re.IGNORECASE
        ):
            policy_question = q
            if numeric:
                clauses = re.split(r"\band\b|[?;,]", q, flags=re.IGNORECASE)
                policy_question = next(
                    (
                        part.strip()
                        for part in clauses
                        if re.search(
                            r"\b(review\w*|acknowledge\w*|policy|procedure)\b", part, re.IGNORECASE
                        )
                    ),
                    q,
                )
            result["policy"] = (
                answer(db, site, user[2], policy_question)
                if user[2] == "operations" or os.getenv("CAREOPS_LOCAL_NETWORK") == "1"
                else MISSING
            )
        return result
