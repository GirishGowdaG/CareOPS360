"""Loopback HTTP checks on the disposable integration database."""

import json
import os
import secrets
import threading
import time

import httpx
import uvicorn
from psycopg import sql
from psycopg.conninfo import make_conninfo

from integration.browser_stack import exercise_browser
from integration.daily import exercise_daily
from integration.vector_stack import exercise_vector
from services.api import REPORTS, app
from services.sessions import account


def exercise_http(db):
    db.execute("RESET ROLE")
    password = secrets.token_hex(32)
    db.execute(
        sql.SQL("CREATE ROLE http_test LOGIN PASSWORD {} IN ROLE co_app").format(
            sql.Literal(password)
        )
    )
    os.environ["CAREOPS_APP_DSN"] = make_conninfo(
        host="127.0.0.1", port=15432, dbname="careops", user="http_test", password=password
    )
    accounts = {}

    def auth(site, role="operations"):
        token = secrets.token_hex(24)
        accounts[token] = [site + "-tester", site, role]
        return {"Authorization": "Bearer " + token}

    ops, other = auth("H01"), auth("H02")
    readers = {section: auth("H01", min(roles)) for section, roles in REPORTS.items()}
    os.environ["CAREOPS_ACCOUNTS"] = json.dumps(accounts)
    db.execute("SET ROLE co_writer")
    for section in REPORTS:
        for site in ("H01", "H02"):
            db.execute(
                """INSERT INTO co.reports VALUES (%s,'fixture',%s,jsonb_build_object('source',%s::text),clock_timestamp())""",
                (site, section, site),
            )
    server = uvicorn.Server(
        uvicorn.Config(
            app, host="127.0.0.1", port=8000, access_log=False, timeout_graceful_shutdown=4
        )
    )
    worker = threading.Thread(target=server.run, daemon=True)
    worker.start()
    try:
        for _ in range(100):
            if server.started:
                break
            time.sleep(0.05)
        assert server.started
        with httpx.Client(
            base_url="http://127.0.0.1:8000/v1/", trust_env=False, timeout=5
        ) as client:
            for section, headers in readers.items():
                assert client.get(section, headers=headers).raise_for_status().json()["data"] == {
                    "source": "H01"
                }
            assert client.get("hospitals/H02/capacity", headers=ops).status_code == 403
            capacity = client.get("hospitals/H01/capacity", headers=ops).raise_for_status().json()
            assert (capacity["occupied"], capacity["free"]) == (9, 1)
            result = client.post(
                "assistant/ask", headers=ops, json={"question": "How many free beds?"}
            )
            assert result.raise_for_status().json()["capacity"]["free"] == 1
            assert client.get("alerts", headers=other).json() == []
            (alert,) = client.get("alerts", headers=ops).raise_for_status().json()
            path = f"alerts/{alert['id']}/acknowledge"
            assert client.post(path, headers=other).status_code == 404
            ack = client.post(path, headers=ops).raise_for_status().json()
            assert ack["actor"] == "H01-tester" and ack["at"]
            assert client.post(path, headers=ops).raise_for_status().json() == ack
            with client.stream(
                "GET", "live/events", headers={**ops, "Last-Event-ID": str(capacity["seq"] - 1)}
            ) as response:
                lines = response.raise_for_status().iter_lines()
                assert next(lines) == f"id: {capacity['seq']}"
                assert json.loads(next(lines).removeprefix("data: "))["occupied"] == 9
        print("PASS 12 HTTP paths, cross-site denial, repeated acknowledgement and SSE resume")
        exercise_daily(db)
        exercise_vector(db)
        if os.environ.get("CAREOPS_BROWSER_TEST") == "1":
            browser_password = secrets.token_hex(24)
            os.environ["CAREOPS_USERS"] = json.dumps(
                {"operator": account(browser_password, "H01", "operations")}
            )
            exercise_browser(db, browser_password)
    finally:
        server.should_exit = True
        worker.join(timeout=8)
        assert not worker.is_alive()
