"""Single-process loopback sessions for the synthetic demonstration."""

import hashlib
import json
import os
import re
import secrets
import threading
import time

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field

router = APIRouter(prefix="/v1/session", include_in_schema=False)
ORIGIN = "http://127.0.0.1:3000"
COOKIE = "careops_session"
TTL = 900
lock = threading.Lock()
sessions = {}


class Login(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    username: str = Field(min_length=1, max_length=48, pattern=r"^[a-zA-Z0-9_-]+$")
    password: str = Field(min_length=12, max_length=128)


def derive(password, salt):
    return hashlib.scrypt(
        password.encode(), salt=bytes.fromhex(salt), n=2**15, r=8, p=1, maxmem=67108864
    ).hex()


def account(password, site, role):
    if not re.fullmatch(r"H(0[1-9]|10)", site) or role not in {
        "operations",
        "finance",
        "analyst",
        "policy_reader",
    }:
        raise ValueError("invalid account")
    salt = secrets.token_hex(16)
    return {"salt": salt, "hash": derive(password, salt), "site": site, "role": role}


def valid(sid):
    with lock:
        record = sessions.get(sid)
        if record and record["expires"] > time.monotonic():
            return record
        sessions.pop(sid, None)
        return None


def authenticate(request):
    sid = request.cookies.get(COOKIE)
    record = valid(sid)
    if not record:
        raise HTTPException(401, "Session expired")
    if request.method != "GET" and (
        request.headers.get("origin") != ORIGIN
        or not secrets.compare_digest(request.headers.get("x-csrf-token", ""), record["csrf"])
    ):
        raise HTTPException(403, "Access denied")
    return record["identity"]


@router.post("")
def sign_in(data: Login, request: Request, response: Response):
    if request.headers.get("origin") != ORIGIN:
        raise HTTPException(403)
    users = json.loads(os.environ.get("CAREOPS_USERS", "{}"))
    user = users.get(data.username)
    computed = derive(data.password, user["salt"] if user else "00" * 16)
    if not user or not secrets.compare_digest(computed, user["hash"]):
        raise HTTPException(401, "Sign in failed")
    sid = secrets.token_urlsafe(32)
    csrf = secrets.token_urlsafe(32)
    with lock:
        for key in list(sessions):
            if sessions[key]["expires"] <= time.monotonic():
                sessions.pop(key)
        sessions.pop(request.cookies.get(COOKIE), None)
        sessions[sid] = {
            "identity": (data.username, user["site"], user["role"]),
            "expires": time.monotonic() + TTL,
            "csrf": csrf,
        }
    response.set_cookie(COOKIE, sid, max_age=TTL, httponly=True, samesite="strict", path="/v1")
    return {"site": user["site"], "role": user["role"], "csrf": csrf}


@router.delete("")
def sign_out(request: Request, response: Response):
    authenticate(request)
    with lock:
        sessions.pop(request.cookies.get(COOKIE), None)
    response.delete_cookie(COOKIE, path="/v1")
    return {"signed_out": True}


if __name__ == "__main__":
    import getpass

    password = getpass.getpass("Set a private local demonstration password (12-128 characters) ")
    credentials = Login(username="operator", password=password)
    os.environ["CAREOPS_USERS"] = json.dumps(
        {"operator": account(credentials.password, "H01", "operations")}
    )
    import uvicorn

    uvicorn.run("services.api:app", host="127.0.0.1", port=8000, access_log=False)
