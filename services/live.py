"""Run with python -m services.live consume or produce <path to JSONL>."""

import argparse
import os
from email.message import EmailMessage
from pathlib import Path
from smtplib import SMTP

import psycopg
from confluent_kafka import Consumer, Producer
from psycopg.types.json import Jsonb

from careops360.ward import Stay, Ward, decode

TOPIC = "careops360.stays.v1"
BROKER = "127.0.0.1:19092"


def publish(path):
    producer = Producer(
        {
            "bootstrap.servers": BROKER,
            "acks": "all",
            "enable.idempotence": True,
            "delivery.timeout.ms": 30000,
        }
    )
    errors = []

    def delivered(err, msg):
        if err:
            errors.append(str(err))
        else:
            print(msg.topic(), msg.partition(), msg.offset())

    with Path(path).open("rb") as stream:
        for raw in stream:
            e = decode(raw)
            producer.produce(
                TOPIC, key=e.key.encode(), value=e.canonical().encode(), on_delivery=delivered
            )
            producer.poll(0)
    if producer.flush(35) or errors:
        raise RuntimeError("Kafka delivery incomplete")


def project(db, msg, decoder=decode):
    raw = msg.value() or b""
    position = (msg.topic(), msg.partition(), msg.offset())
    with db.transaction():
        inserted = db.execute(
            "INSERT INTO co.deliveries(topic,part,pos,raw,outcome) VALUES(%s,%s,%s,%s,'received') ON CONFLICT DO NOTHING RETURNING pos",
            (*position, raw),
        ).fetchone()
        if not inserted:
            if (
                bytes(
                    db.execute(
                        "SELECT raw FROM co.deliveries WHERE topic=%s AND part=%s AND pos=%s",
                        position,
                    ).fetchone()[0]
                )
                != raw
            ):
                raise ValueError("offset collision")
            return "replay"
        try:
            event = decoder(raw)
        except ValueError:
            outcome = "malformed"
        else:
            outcome = "key mismatch" if msg.key() != event.key.encode() else apply_event(db, event)
        db.execute(
            "UPDATE co.deliveries SET outcome=%s WHERE topic=%s AND part=%s AND pos=%s",
            (outcome, *position),
        )
        return outcome


def apply_event(db, e):
    site = e.hospital_id
    db.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", ("careops:" + site,))
    threshold = db.execute("SELECT threshold FROM co.hospitals WHERE site=%s", (site,)).fetchone()
    if not threshold:
        return "unknown hospital"
    beds = {r[0] for r in db.execute("SELECT bed FROM co.staffed WHERE site=%s", (site,))}
    ward = Ward(site, beds, threshold[0])
    ward.stays = {
        k: Stay(v, b)
        for k, v, b in db.execute(
            "SELECT encounter,version,bed FROM co.beds WHERE site=%s AND (NOT closed OR encounter=%s)",
            (site, e.encounter_id),
        )
    }
    previous = db.execute(
        "SELECT payload FROM co.events WHERE site=%s AND event_id=%s", (site, e.event_id)
    ).fetchone()
    payload = e.model_dump(mode="json")
    if previous:
        if previous[0] == payload:
            return "duplicate"
        outcome = "conflict"
    else:
        outcome = ward.apply(e)
    if outcome != "applied":
        db.execute(
            "INSERT INTO co.review(site,event_id,reason,payload) VALUES(%s,%s,%s,%s)",
            (site, e.event_id, outcome, Jsonb(payload)),
        )
        return outcome
    db.execute(
        "INSERT INTO co.events(site,event_id,encounter,version,payload) VALUES(%s,%s,%s,%s,%s)",
        (site, e.event_id, e.encounter_id, e.source_version, Jsonb(payload)),
    )
    stay = ward.stays[e.encounter_id]
    db.execute(
        """INSERT INTO co.beds(site,encounter,version,bed,closed) VALUES(%s,%s,%s,%s,%s)
      ON CONFLICT(site,encounter) DO UPDATE SET version=excluded.version,bed=excluded.bed,closed=excluded.closed""",
        (site, e.encounter_id, stay.version, stay.bed, stay.bed is None),
    )
    db.execute(
        "INSERT INTO co.changes(site,event_id,occupied,staffed,occurred) VALUES(%s,%s,%s,%s,%s)",
        (site, e.event_id, ward.occupied, len(beds), e.occurred_at),
    )
    if ward.alerts:
        db.execute(
            "INSERT INTO co.alerts(site,kind,incident) VALUES(%s,'capacity',%s)", (site, e.event_id)
        )
    elif ward.occupied * 100 <= threshold[0] * len(beds):
        db.execute(
            "UPDATE co.alerts SET resolved=now() WHERE site=%s AND kind='capacity' AND resolved IS NULL",
            (site,),
        )
    return outcome


def consume(db):
    client = Consumer(
        {
            "bootstrap.servers": BROKER,
            "group.id": "careops360-ward-v1",
            "enable.auto.commit": False,
            "enable.auto.offset.store": False,
            "auto.offset.reset": "earliest",
        }
    )
    client.subscribe([TOPIC])
    try:
        while True:
            msg = client.poll(1)
            if msg is None:
                continue
            if msg.error():
                raise RuntimeError(str(msg.error()))
            result = project(db, msg)
            client.commit(message=msg, asynchronous=False)
            print(msg.partition(), msg.offset(), result, flush=True)
    finally:
        client.close()


def deliver(db):
    with db.transaction():
        row = db.execute("""SELECT id,site,kind,tries FROM co.alerts WHERE delivered IS NULL
        AND kind IN ('capacity','low stock') AND tries<5 AND retry_at<=now()
        ORDER BY id LIMIT 1 FOR UPDATE OF alerts SKIP LOCKED""").fetchone()
        if not row:
            return False
        key, site, kind, tries = row
        mail = EmailMessage()
        mail["From"] = "alerts@careops.invalid"
        mail["To"] = "desk@careops.invalid"
        mail["Subject"] = f"{site} {kind} incident {key}"
        mail["Message-ID"] = f"<alert-{key}@careops.invalid>"
        mail.set_content("Synthetic exercise. Review the scoped alert history.")
        try:
            with SMTP("127.0.0.1", 11025, timeout=5) as smtp:
                smtp.send_message(mail)
        except OSError:
            db.execute(
                "UPDATE co.alerts SET tries=tries+1,retry_at=now()+make_interval(secs=>%s) WHERE id=%s",
                (2**tries, key),
            )
            return False
        db.execute("UPDATE co.alerts SET delivered=now() WHERE id=%s", (key,))
        return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["produce", "consume", "mail"])
    parser.add_argument("input", nargs="?")
    args = parser.parse_args()
    if args.action == "produce":
        if not args.input:
            parser.error("JSONL path required")
        publish(args.input)
    else:
        with psycopg.connect(
            os.environ["CAREOPS_WRITER_DSN"], autocommit=True, connect_timeout=5
        ) as db:
            if args.action == "consume":
                consume(db)
            else:
                while deliver(db):
                    pass
