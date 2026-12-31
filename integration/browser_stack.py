"""Check the rendered census against Kafka and the SQL sequence without page reload."""

import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from confluent_kafka import Consumer, TopicPartition

from services.live import BROKER, TOPIC, project, publish


def exercise_browser(db, token):
    client = Consumer(
        {"bootstrap.servers": BROKER, "group.id": "browser-check", "enable.auto.commit": False}
    )
    client.assign([TopicPartition(TOPIC, 0, 19)])
    with (
        TemporaryDirectory() as folder,
        subprocess.Popen(
            ["node", "integration/browser.cjs"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
        ) as chrome,
    ):
        try:
            print(token, file=chrome.stdin, flush=True)
            assert chrome.stdout.readline().strip() == "ready"
            for index, (stay, version, kind, bed, prior) in enumerate(
                [
                    (8, 2, "DISCHARGE", "B08", None),
                    (11, 1, "ADMIT", "B08", None),
                    (11, 2, "TRANSFER", "B09", "B08"),
                    (11, 3, "DISCHARGE", "B09", None),
                ]
            ):
                event = {
                    "event_id": f"EV-H01-{stay:03}-{version:02}",
                    "hospital_id": "H01",
                    "encounter_id": f"ENC-{stay:03}",
                    "event_type": kind,
                    "source_version": version,
                    "bed_id": bed,
                    "previous_bed": prior,
                    "occurred_at": f"2026-04-06T11:0{index}:00+05:30",
                }
                path = Path(folder) / "event.jsonl"
                path.write_text(json.dumps(event) + "\n")
                publish(path)
                msg = client.poll(10)
                assert msg and not msg.error() and msg.key() == f"H01|ENC-{stay:03}".encode()
                assert project(db, msg) == "applied"
                client.commit(message=msg, asynchronous=False)
                seq = db.execute("SELECT max(seq) FROM co.changes WHERE site='H01'").fetchone()[0]
                print(seq, file=chrome.stdin, flush=True)
                assert chrome.stdout.readline().strip() == "seen", index
            assert chrome.wait(timeout=10) == 0
            print("PASS Chrome recovered after network failure and displayed 9,8,9,9,8")
        finally:
            client.close()
            if chrome.poll() is None:
                chrome.terminate()
