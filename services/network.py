"""Single-writer local synthetic feed. PostgreSQL is the durable consumer checkpoint."""

import json
import time
from datetime import UTC, datetime

from confluent_kafka import Consumer, KafkaException, Producer, TopicPartition
from confluent_kafka.admin import AdminClient, NewTopic
from pydantic import Field

from careops360.ward import Change, unique_keys
from services.live import BROKER, deliver, project

TOPIC = "careops360.network.live.v1"
SITES = tuple(f"H{i:02}" for i in range(1, 11))


class NetworkChange(Change):
    event_id: str = Field(pattern=r"^EV-H[0-9]{2}-[0-9]{3,12}-[0-9]{2}$")
    encounter_id: str = Field(pattern=r"^ENC-[0-9]{3,12}$")


def parse(raw):
    return NetworkChange.model_validate(json.loads(raw.decode(), object_pairs_hook=unique_keys))


def plan(site, beds, active, last):
    free = sorted(set(beds) - {row[2] for row in active})
    target = min(len(beds) - 1, 7 + int(site[1:]) % 3)
    if len(active) < target:
        stay, version, bed, kind = f"ENC-{last + 1:03}", 1, free[0], "ADMIT"
        prior = None
    else:
        stay, v, current = max(active, key=lambda row: int(row[0][4:]))
        version = v + 1
        if v == 1 and free and len(active) == target:
            kind, bed, prior = "TRANSFER", free[0], current
        else:
            kind, bed, prior = "DISCHARGE", current, None
    return NetworkChange(
        event_id=f"EV-{site}-{stay[4:]}-{version:02}",
        hospital_id=site,
        encounter_id=stay,
        source_version=version,
        bed_id=bed,
        previous_bed=prior,
        event_type=kind,
        occurred_at=datetime.now(UTC).isoformat(timespec="seconds"),
    )


def resume(db, consumer):
    part = TopicPartition(TOPIC, 0)
    for retry in range(10):
        try:
            low, high = consumer.get_watermark_offsets(part, timeout=12)
            break
        except KafkaException:
            if retry == 9:
                raise
            time.sleep(1)
    start = db.execute(
        "SELECT coalesce(max(pos)+1,0) FROM co.deliveries WHERE topic=%s AND part=0", (TOPIC,)
    ).fetchone()[0]
    if not low <= start <= high:
        raise RuntimeError("Missing broker history or reset topic")
    consumer.assign([TopicPartition(TOPIC, 0, start)])
    return start, high


def drain(db, consumer, pos, end):
    deadline = time.monotonic() + 45
    while pos < end:
        msg = consumer.poll(1)
        if time.monotonic() > deadline:
            raise TimeoutError("Projection stalled")
        if msg is None:
            continue
        if msg.error() or msg.offset() != pos:
            raise RuntimeError("Unexpected Kafka position")
        result = project(db, msg, decoder=parse)
        if result not in {"applied", "replay", "duplicate"}:
            raise RuntimeError(f"Review delivery {pos}: {result}")
        pos += 1
    consumer.commit(offsets=[TopicPartition(TOPIC, 0, pos)], asynchronous=False)
    return pos


def run(db, rounds=None, interval=15):
    if not db.execute("SELECT pg_try_advisory_lock(hashtext(%s))", (TOPIC,)).fetchone()[0]:
        raise RuntimeError("Feed already running")
    config = {"bootstrap.servers": BROKER}
    admin = AdminClient(config)
    if TOPIC not in admin.list_topics(timeout=10).topics:
        admin.create_topics([NewTopic(TOPIC, 1, 1)])[TOPIC].result(timeout=15)
    producer = Producer(
        {**config, "enable.idempotence": True, "acks": "all", "message.timeout.ms": 15000}
    )
    consumer = Consumer({**config, "group.id": TOPIC, "enable.auto.commit": False})
    try:
        pos = drain(db, consumer, *resume(db, consumer))
        inventory = {s: [] for s in SITES}
        for site, bed in db.execute("SELECT site,bed FROM co.staffed"):
            if site in inventory:
                inventory[site].append(bed)
        if any(len(b) != 10 for b in inventory.values()):
            raise ValueError("Expected ten staffed beds per site")
        count = 0
        while rounds is None or count < rounds:
            started = time.monotonic()
            active = {s: [] for s in SITES}
            for site, enc, v, b in db.execute(
                "SELECT site,encounter,version,bed FROM co.beds WHERE NOT closed"
            ):
                active[site].append((enc, v, b))
            last = dict(
                db.execute(
                    "SELECT site,max(substr(encounter,5)::bigint) FROM co.beds GROUP BY site"
                )
            )
            errors = []

            def receipt(error, message, errors=errors):
                if error:
                    errors.append(error)

            for site in SITES:
                event = plan(site, inventory[site], active[site], last.get(site, 0))
                producer.produce(
                    TOPIC,
                    key=event.key.encode(),
                    value=event.canonical().encode(),
                    on_delivery=receipt,
                )
            if producer.flush(20) or errors:
                raise RuntimeError("Kafka delivery incomplete")
            pos = drain(db, consumer, pos, pos + len(SITES))
            print(f"Projected through {pos - 1} in {time.monotonic() - started:.3f}s", flush=True)
            for _ in SITES:
                if not deliver(db):
                    break
            count += 1
            if rounds is None or count < rounds:
                time.sleep(interval)
    finally:
        consumer.close()
