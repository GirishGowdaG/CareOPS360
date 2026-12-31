"""Publish out-of-order events and altered duplicates to the same Kafka topic."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from services.live import project, publish


def exercise_order(db, client):
    start = json.loads(Path("examples/H01_flow.jsonl").read_text().splitlines()[8])
    opening = dict(start, encounter_id="ENC-011", event_id="EV-H02-011-01", hospital_id="H02")
    # B09 is the only open bed. Use an empty H02 ward for the transfer.
    move = dict(
        opening,
        event_id="EV-H02-011-02",
        source_version=2,
        event_type="TRANSFER",
        bed_id="B10",
        previous_bed="B09",
        occurred_at="2026-04-06T10:04:00+05:30",
    )
    close = dict(
        opening,
        event_id="EV-H02-011-03",
        source_version=3,
        event_type="DISCHARGE",
        bed_id="B10",
        occurred_at="2026-04-06T10:05:00+05:30",
    )
    events = [start, dict(start, bed_id="B10"), close, opening, move, close]
    with TemporaryDirectory() as folder:
        path = Path(folder) / "events.jsonl"
        path.write_text("".join(json.dumps(e) + "\n" for e in events))
        publish(path)
    for i, want in enumerate(["duplicate", "conflict", "gap", "applied", "applied", "applied"]):
        msg = client.poll(10)
        assert msg and not msg.error() and msg.offset() == 13 + i
        assert msg.key() == (b"H01|ENC-009" if i < 2 else b"H02|ENC-011")
        assert project(db, msg) == want
        client.commit(message=msg, asynchronous=False)
    assert db.execute(
        "SELECT version,closed FROM co.beds WHERE site='H01' AND encounter='ENC-009'"
    ).fetchone() == (2, True)
    assert db.execute("SELECT count(*) FROM co.beds WHERE site='H01' AND bed='B09'").fetchone() == (
        0,
    )
    assert db.execute("SELECT reason FROM co.review ORDER BY logged").fetchall() == [
        ("conflict",),
        ("gap",),
    ]
    assert db.execute(
        "SELECT version,closed FROM co.beds WHERE site='H02' AND encounter='ENC-011'"
    ).fetchone() == (3, True)
    print("PASS late replay, conflict review, reordered transfer chain and stable Kafka keys")
