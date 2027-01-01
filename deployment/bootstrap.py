"""One-time setup and resumable synthetic replay for a dedicated CareOps database."""

import hashlib
import secrets
import time
from pathlib import Path

import httpx
import psycopg
from confluent_kafka import Consumer, Producer, TopicPartition
from confluent_kafka.admin import AdminClient, NewTopic
from psycopg import sql

from careops360.ward import decode
from deployment.client import HOME, load, store
from services.live import BROKER, TOPIC, deliver, project


def connect(user="postgres"):
    key = "database.bin" if user == "postgres" else user + ".bin"
    return psycopg.connect(
        host="127.0.0.1",
        port=15432,
        dbname="careops",
        user=user,
        password=load(key),
        autocommit=True,
        connect_timeout=10,
    )


def initialize(db):
    if db.execute("SELECT to_regnamespace('co')").fetchone() == (None,):
        for path in sorted(Path("migrations").glob("*.sql")):
            db.execute(path.read_text(encoding="utf8"))
        db.execute("CREATE TABLE co.desktop_version(name text primary key,digest text)")
        for path in sorted(Path("migrations").glob("*.sql")):
            db.execute(
                "INSERT INTO co.desktop_version VALUES (%s,%s)",
                (path.name, hashlib.sha256(path.read_bytes()).hexdigest()),
            )
    for path in sorted(Path("migrations").glob("*.sql")):
        if db.execute(
            "SELECT digest FROM co.desktop_version WHERE name=%s", (path.name,)
        ).fetchone() != (hashlib.sha256(path.read_bytes()).hexdigest(),):
            raise ValueError("Migration drift. Check the dedicated project database.")
    for user, role in [("desktop_api", "co_app"), ("desktop_writer", "co_writer")]:
        if not (HOME / (user + ".bin")).exists():
            store(user + ".bin", secrets.token_hex(32))
        if not db.execute("SELECT 1 FROM pg_roles WHERE rolname=%s", (user,)).fetchone():
            db.execute(
                sql.SQL("CREATE ROLE {} LOGIN PASSWORD {} IN ROLE {}").format(
                    sql.Identifier(user), sql.Literal(load(user + ".bin")), sql.Identifier(role)
                )
            )
    db.execute("GRANT SELECT ON co.reports TO desktop_writer")


def replay(db):
    admin = AdminClient({"bootstrap.servers": BROKER})
    if TOPIC not in admin.list_topics(timeout=15).topics:
        admin.create_topics(
            [NewTopic(TOPIC, num_partitions=1, replication_factor=1)], request_timeout=20
        )[TOPIC].result()
    consumer = Consumer(
        {"bootstrap.servers": BROKER, "group.id": "desktop-h01", "enable.auto.commit": False}
    )
    try:
        tp = TopicPartition(TOPIC, 0, 0)
        low, high = consumer.get_watermark_offsets(tp, timeout=20)
        events = [
            decode(line) for line in Path("examples/H01_flow.jsonl").read_bytes().splitlines()
        ]
        if low != 0 or high > len(events):
            raise ValueError("unexpected existing topic history")
        producer = Producer({"bootstrap.servers": BROKER, "enable.idempotence": True})
        for event in events[high:]:
            producer.produce(TOPIC, key=event.key.encode(), value=event.canonical().encode())
        if producer.flush(30):
            raise RuntimeError("broker unavailable")
        consumer.assign([tp])
        for offset, event in enumerate(events):
            message = consumer.poll(20)
            if (
                not message
                or message.error()
                or message.offset() != offset
                or message.value() != event.canonical().encode()
            ):
                raise RuntimeError("topic differs from synthetic fixture")
            project(db, message)
            consumer.commit(message=message, asynchronous=False)
    finally:
        consumer.close()
    if db.execute(
        "SELECT count(*) FROM co.changes WHERE site='H01' AND event_id IN (SELECT convert_from(raw,'UTF8')::jsonb->>'event_id' FROM co.deliveries WHERE topic=%s AND outcome='applied')",
        (TOPIC,),
    ).fetchone() != (11,):
        raise ValueError("unexpected occupancy changes")
    deliver(db)
    time.sleep(1)
    count = (
        httpx.get("http://127.0.0.1:18025/api/v1/messages", trust_env=False)
        .raise_for_status()
        .json()["total"]
    )
    print("Verified 13 deliveries, 11 effects, Mailpit count", count)
    print(
        db.execute(
            "SELECT site,occupied,staffed FROM co.changes ORDER BY seq DESC LIMIT 1"
        ).fetchone()
    )


if __name__ == "__main__":
    with connect() as db:
        initialize(db)
    with connect("desktop_writer") as db:
        replay(db)
