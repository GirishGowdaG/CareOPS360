"""Check that the already-built site actually renders the new release."""

import json
import os
import secrets
import subprocess
import threading
import time

import psycopg
import uvicorn
from psycopg import sql
from psycopg.conninfo import make_conninfo

from services.api import app
from services.sessions import account


def run():
    if os.getenv("CAREOPS_ISOLATED_TEST") != "1":
        raise RuntimeError("fresh runner only")
    password = secrets.token_hex(32)
    dsn = make_conninfo(
        host="127.0.0.1",
        port=15432,
        dbname="careops",
        user="postgres",
        password=os.environ["PG_BOOTSTRAP_PASSWORD"],
    )
    with psycopg.connect(dsn, autocommit=True) as db:
        db.execute(
            sql.SQL("CREATE ROLE report_browser LOGIN PASSWORD {} IN ROLE co_app").format(
                sql.Literal(password)
            )
        )
        (release,) = db.execute(
            "SELECT DISTINCT release_id FROM co.reports WHERE release_id<>'fixture'"
        ).fetchone()
        assert db.execute(
            "SELECT count(*) FROM co.reports WHERE release_id=%s", (release,)
        ).fetchone() == (7,)
    os.environ["CAREOPS_APP_DSN"] = make_conninfo(dsn, user="report_browser", password=password)
    users = {role: secrets.token_hex(20) for role in ["operations", "finance", "analyst"]}
    os.environ["CAREOPS_USERS"] = json.dumps(
        {role: account(value, "H01", role) for role, value in users.items()}
    )
    server = uvicorn.Server(
        uvicorn.Config(
            app, host="127.0.0.1", port=8000, access_log=False, timeout_graceful_shutdown=3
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
        subprocess.run(
            ["node", "integration/published.cjs"],
            input=json.dumps({"users": users, "release": release}) + "\n",
            text=True,
            timeout=90,
            check=True,
        )
    finally:
        server.should_exit = True
        worker.join(timeout=7)


if __name__ == "__main__":
    run()
