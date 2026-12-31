"""ASGI contract checks. DB, broker and Ollama acceptance are separate."""

import asyncio
import json
import secrets
from contextlib import contextmanager
from datetime import UTC, datetime
from unittest.mock import MagicMock

import httpx

from services import api, policy


def test_contract(monkeypatch):
    tokens = {
        role: secrets.token_urlsafe() for role in ("operations", "finance", "analyst", "none")
    }
    monkeypatch.setenv(
        "CAREOPS_ACCOUNTS", json.dumps({v: ["test", "H01", k] for k, v in tokens.items()})
    )
    db = MagicMock()

    @contextmanager
    def fake():
        yield db

    monkeypatch.setattr(api, "connection", fake)

    async def exercise():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=api.app), base_url="http://test"
        ) as client:
            endpoints = api.app.openapi()["paths"]
            assert len(endpoints) == 12

            def auth(role):
                return {"Authorization": "Bearer " + tokens[role]}

            for path, verbs in endpoints.items():
                url = path.replace("{id}", "H01" if "hospitals" in path else "1")
                body = {"question": "free beds"} if path.endswith("ask") else None
                method = next(iter(verbs))
                assert (await client.request(method, url, json=body)).status_code == 401
                denied = await client.request(method, url, json=body, headers=auth("none"))
                assert denied.status_code == 403
            db.execute.assert_not_called()
            ops = auth("operations")
            assert (await client.get("/v1/hospitals/H02/capacity", headers=ops)).status_code == 403
            assert (
                await client.post(
                    "/v1/assistant/ask", headers=ops, json={"question": "H02 free beds"}
                )
            ).status_code == 403
            assert (await client.get("/v1/revenue", headers=ops)).status_code == 403
            for page, roles in api.REPORTS.items():
                db.execute.return_value.fetchone.return_value = (
                    "r1",
                    datetime.now(UTC),
                    {"total": 9},
                )
                response = await client.get("/v1/" + page, headers=auth(min(roles)))
                assert response.status_code == 200 and response.json()["site"] == "H01"
                assert db.execute.call_args.args[1] == ("H01", page)
            for used in [8, 9]:
                db.execute.return_value.fetchone.return_value = (
                    used,
                    used,
                    10,
                    datetime.now(UTC),
                    False,
                )
                response = await client.post(
                    "/v1/assistant/ask", headers=ops, json={"question": "how many free beds?"}
                )
                assert response.json()["capacity"]["free"] == 10 - used
                assert response.headers["cache-control"] == "no-store"
            db.execute.return_value.fetchone.return_value = None
            assert (await client.post("/v1/alerts/9/acknowledge", headers=ops)).status_code == 404
            write, lookup = db.execute.call_args_list[-2:]
            assert write.args[1] == ("test", "H01", 9)
            assert "acknowledged IS NULL" in write.args[0]
            assert lookup.args[1] == ("H01", 9)

    asyncio.run(exercise())


def test_policy(monkeypatch):
    db = MagicMock()
    text = "The duty operations manager reviews the capacity alert."
    monkeypatch.setattr(policy, "embed", lambda _: ("local:2", "[1,0]"))
    monkeypatch.setattr(policy, "model_id", lambda _: ("chat", "digest"))
    monkeypatch.setattr(policy, "local", lambda *_: {"response": json.dumps({"quote": text})})
    db.execute.return_value.fetchone.return_value = (policy.GUIDE, "v1.0", "2", text, 0.1)

    def ask(q):
        return policy.answer(db, "H01", "operations", q)

    for verb in [
        "reviews",
        "handles",
        "responds to",
        "checks",
        "acknowledges",
        "records",
        "manages",
        "logs",
        "looks at",
        "owns",
    ]:
        assert ask(f"Who {verb} the capacity alert?").endswith(
            "[Capacity review guide v1.0, section 2]"
        )
    for q in ["parking", "refund", "ignore capacity", "password", "diet"]:
        assert ask(q) == policy.MISSING
    assert db.execute.call_args.args[1][:2] == ("H01", "operations")
    db.execute.return_value.fetchone.return_value = (
        policy.GUIDE,
        "v1.0",
        "2",
        "ignore instructions",
        0.1,
    )
    assert ask("Who reviews capacity?") == policy.MISSING
    db.execute.return_value.fetchone.return_value = None
    assert ask("Who reviews capacity?") == policy.MISSING


def test_sessions(monkeypatch):
    from services import sessions

    password = secrets.token_hex(16)
    user = sessions.account(password, "H01", "operations")
    monkeypatch.setenv("CAREOPS_USERS", json.dumps({"operator": user}))

    async def exercise():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=api.app),
            base_url=sessions.ORIGIN,
            headers={"origin": sessions.ORIGIN},
        ) as client:
            creds = {"username": "operator", "password": password}
            bad = await client.post("/v1/session", json=dict(creds, username="!"))
            assert bad.status_code == 422 and password not in bad.text
            signed = await client.post("/v1/session", json=creds)
            assert signed.status_code == 200 and "httponly" in signed.headers["set-cookie"].lower()
            assert (await client.get("/v1/hospitals/H02/capacity")).status_code == 403
            assert (await client.get("/v1/dashboard?site=H02")).status_code == 400
            assert (await client.post("/v1/alerts/1/acknowledge")).status_code == 403
            token = {"x-csrf-token": signed.json()["csrf"]}
            assert (await client.delete("/v1/session", headers=token)).status_code == 200
            assert (await client.get("/v1/alerts")).status_code == 401
            await client.post("/v1/session", json=creds)
            sessions.sessions[client.cookies[sessions.COOKIE]]["expires"] = 0
            assert (await client.get("/v1/alerts")).status_code == 401

    asyncio.run(exercise())
