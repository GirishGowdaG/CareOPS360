"""Synthetic FastAPI deployment behind the Databricks Apps identity proxy."""

import hashlib
import json
import os
import secrets
import time
from pathlib import Path
from threading import Lock
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field

if __package__:
    from .assistant import converse
else:
    from assistant import converse


class Login(BaseModel):
    role: Literal["admin", "staff", "patient"]
    password: str = Field(min_length=1, max_length=128)


class ShiftReport(BaseModel):
    day: str = Field(max_length=10)
    site: str = Field(pattern=r"^H(0[1-9]|10)$")
    shift: int = Field(strict=True, ge=0, le=2)
    member: int = Field(strict=True, ge=0, le=1)
    phase: Literal["On duty", "Handed over", "Complete"]
    done: int = Field(strict=True, ge=0, le=8)


class Question(BaseModel):
    audience: Literal["patient", "staff"]
    site: str = Field(pattern=r"^H(0[1-9]|10)$")
    question: str = Field(min_length=2, max_length=800)
    previous: str = Field(default="", max_length=800)


def create_app(root):
    owner = (root / "owner.txt").read_text().strip().casefold()
    if not owner:
        raise ValueError("Missing owner")
    grants_file = root / "chat-access.json"
    grants = json.loads(grants_file.read_bytes()) if grants_file.exists() else {}
    named_file = root / "dashboard-access.json"
    named = json.loads(named_file.read_bytes()) if named_file.exists() else {}
    data = json.loads((root / "release.json").read_bytes())
    auth_file = root / "roles.json"
    accounts = json.loads(auth_file.read_bytes()) if auth_file.exists() else {}
    sessions = {}
    attempts = {}
    lock = Lock()
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        return JSONResponse({"detail": "Invalid input"}, status_code=422)

    @app.middleware("http")
    async def protect(request, call_next):
        response = await call_next(request)
        response.headers.update(
            {
                "Cache-Control": "private, no-store",
                "Content-Security-Policy": "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'",
                "Referrer-Policy": "no-referrer",
                "X-Content-Type-Options": "nosniff",
            }
        )
        return response

    @app.get("/")
    async def index():
        return FileResponse(root / "index.html")

    @app.get("/app.js")
    async def script():
        return FileResponse(root / "app.js", media_type="text/javascript")

    @app.get("/app.css")
    async def css():
        return FileResponse(root / "app.css", media_type="text/css")

    def email_of(request):
        emails = request.headers.getlist("x-forwarded-email")
        if not emails:
            raise HTTPException(401)
        if len(emails) != 1 or not emails[0]:
            raise HTTPException(403)
        return emails[0].casefold()

    def identity(request):
        email = email_of(request)
        token = request.headers.get("x-careops-session", "")
        if token:
            with lock:
                item = sessions.get(token)
            if not item or item[0] != email or item[2] <= time.monotonic():
                raise HTTPException(401)
            if len(item) == 4:
                return {"role": item[1], "site": item[3], "dashboard": True}
            return {"role": item[1]}
        if email != owner:
            if email in grants:
                return grants[email]
            raise HTTPException(403)
        raise HTTPException(401)

    @app.post("/v1/workspace-login")
    def workspace_login(request: Request):
        email = email_of(request)
        entry = named.get(email)
        if (
            request.headers.get("sec-fetch-site", "same-origin") != "same-origin"
            or not entry
            or entry.get("role") not in {"staff", "patient"}
            or entry.get("site") not in {r["site"] for r in data["hospitals"]}
        ):
            raise HTTPException(403)
        token = secrets.token_urlsafe(32)
        with lock:
            for key in list(sessions):
                if sessions[key][2] <= time.monotonic():
                    del sessions[key]
            sessions[token] = (email, entry["role"], time.monotonic() + 1800, entry["site"])
        return {"token": token, "role": entry["role"]}

    @app.post("/v1/login")
    def login(request: Request, form: Login):
        email = email_of(request)
        if email != owner or request.headers.get("sec-fetch-site", "same-origin") != "same-origin":
            raise HTTPException(403)
        now = time.monotonic()
        with lock:
            recent = [t for t in attempts.get(email, []) if now - t < 60]
            if len(recent) >= 12:
                raise HTTPException(429)
            attempts[email] = recent + [now]
        entry = accounts.get(form.role)
        if not entry:
            raise HTTPException(503)
        hashed = hashlib.pbkdf2_hmac(
            "sha256", form.password.encode(), bytes.fromhex(entry["salt"]), 600000
        )
        if not secrets.compare_digest(hashed.hex(), entry["hash"]):
            raise HTTPException(401)
        token = secrets.token_urlsafe(32)
        with lock:
            for key in list(sessions):
                if sessions[key][2] <= now:
                    del sessions[key]
            sessions[token] = (email, form.role, now + 1800)
        return {"token": token, "role": form.role}

    @app.post("/v1/logout")
    def logout(request: Request):
        identity(request)
        with lock:
            sessions.pop(request.headers.get("x-careops-session", ""), None)
        return {"ok": True}

    @app.get("/v1/access")
    async def access(request: Request):
        return identity(request)

    # One bounded demo snapshot per assigned slot. No identifiers or free text from staff.
    reports = {}

    @app.post("/v1/shift")
    async def report_shift(request: Request, report: ShiftReport):
        grant = identity(request)
        if grant["role"] != "staff" or (
            "site" in grant and (not grant.get("dashboard") or grant["site"] != report.site)
        ):
            raise HTTPException(403)
        if request.headers.get("sec-fetch-site", "same-origin") != "same-origin":
            raise HTTPException(403)
        row = next((r for r in data["hospitals"] if r["site"] == report.site), None)
        if row is None or report.day != data["day"]:
            raise HTTPException(409)
        if report.done > 3 + (row["occupied"] + 1 - report.member) // 2:
            raise HTTPException(422)
        key = f"{report.site}/{report.shift}/{report.member}"
        reports[key] = {"phase": report.phase, "done": report.done}
        return {"ok": True}

    @app.get("/v1/network")
    async def network(request: Request):
        grant = identity(request)
        if "site" in grant and not grant.get("dashboard"):
            raise HTTPException(403)
        if grant["role"] == "admin":
            return {**data, "shift_reports": reports.copy()} if reports else data
        fields = {"site"}
        if grant["role"] == "staff":
            fields.update(
                [
                    "day",
                    "admissions",
                    "occupancy",
                    "occupied",
                    "free",
                    "discharges",
                    "stay_days",
                    "median_hours",
                    "p90_hours",
                    "tests",
                    "over_four",
                    "stock_out",
                    "units",
                    "used",
                    "history",
                    "assets",
                    "scores",
                ]
            )
        return {
            "day": data["day"],
            "hospitals": [
                {k: v for k, v in r.items() if k in fields}
                for r in data["hospitals"]
                if grant.get("site", r["site"]) == r["site"]
            ],
        }

    @app.post("/v1/ask")
    def ask(request: Request, query: Question):
        grant = identity(request)
        if grant.get("site", query.site) != query.site or grant["role"] not in {
            "admin",
            query.audience,
        }:
            raise HTTPException(403)
        if request.headers.get("sec-fetch-site", "same-origin") != "same-origin":
            raise HTTPException(403)
        site = next((r for r in data["hospitals"] if r["site"] == query.site), None)
        if site is None:
            raise HTTPException(404)
        return converse(
            query.audience, site, query.question, query.previous, grant["role"] == "admin"
        )

    return app


def factory():
    return create_app(Path(__file__).parent)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        factory(), host="0.0.0.0", port=int(os.environ["DATABRICKS_APP_PORT"]), access_log=False
    )
