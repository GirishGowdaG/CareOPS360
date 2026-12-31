"""Fresh disposable CI stack only. No remote endpoints or real credentials."""

import os
import secrets
import time
from pathlib import Path

import httpx
import psycopg
from confluent_kafka import Consumer

from integration.daily import exercise_daily
from integration.http_stack import exercise_http
from integration.reorder import exercise_order
from integration.vector_stack import exercise_vector
from services.live import BROKER, TOPIC, deliver, project, publish


def exercise():
    if os.environ.get("CAREOPS_ISOLATED_TEST") != "1":
        raise SystemExit("Requires a fresh isolated stack")
    with psycopg.connect(
        host="127.0.0.1",
        port=15432,
        dbname="careops",
        user="postgres",
        password=os.environ["PG_BOOTSTRAP_PASSWORD"],
        autocommit=True,
        connect_timeout=5,
    ) as db:
        assert db.execute("SELECT to_regnamespace('co')").fetchone()[0] is None
        for path in sorted(Path("migrations").glob("*.sql")):
            db.execute(path.read_text(encoding="utf8"))
        assert db.execute("SELECT extversion FROM pg_extension WHERE extname='vector'").fetchone()
        db.execute("SET ROLE co_writer")
        publish("examples/H01_flow.jsonl")
        config = {
            "bootstrap.servers": BROKER,
            "group.id": "accept-" + secrets.token_hex(6),
            "enable.auto.commit": False,
            "enable.auto.offset.store": False,
            "auto.offset.reset": "earliest",
        }
        client = Consumer(config)
        client.subscribe([TOPIC])
        results = []
        try:
            deadline = time.monotonic() + 60
            while len(results) < 13 and time.monotonic() < deadline:
                msg = client.poll(1)
                if msg is None:
                    continue
                assert not msg.error(), msg.error()
                assert msg.partition() == 0 and msg.offset() == len(results)
                results.append(project(db, msg))
                if len(results) == 9:
                    client.close()
                    client = Consumer(config)
                    client.subscribe([TOPIC])
                    msg = client.poll(20)
                    assert msg and not msg.error() and msg.offset() == 8
                    assert project(db, msg) == "replay"
                    assert db.execute(
                        "SELECT occupied FROM co.changes ORDER BY seq DESC LIMIT 1"
                    ).fetchone() == (9,)
                client.commit(message=msg, asynchronous=False)
            exercise_order(db, client)
        finally:
            client.close()
        assert results == ["applied"] * 9 + ["duplicate", "applied", "applied", "duplicate"], (
            results
        )
        assert db.execute("SELECT count(*) FROM co.alerts").fetchone() == (1,)
        assert db.execute("SELECT count(*) FROM co.beds WHERE bed IS NOT NULL").fetchone() == (9,)
        assert db.execute("SELECT bed FROM co.beds WHERE encounter='ENC-010'").fetchone() == (
            "B10",
        )
        assert deliver(db) and not deliver(db)
        inbox = httpx.get("http://127.0.0.1:18025/api/v1/messages", timeout=5, trust_env=False)
        inbox.raise_for_status()
        assert inbox.json()["total"] == 1
        db.execute("RESET ROLE")
        db.execute("SET ROLE co_app")
        assert db.execute("SELECT count(*) FROM co.changes WHERE site='H01'").fetchone() == (11,)
        assert not db.execute("SELECT has_schema_privilege(current_user,'co','CREATE')").fetchone()[
            0
        ]
        print("PASS 13 deliveries, 11 changes, 9 occupied, B10 retained, one Mailpit message")
        exercise_http(db)
        exercise_daily(db)
        exercise_vector(db)


if __name__ == "__main__":
    exercise()
