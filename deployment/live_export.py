"""Reconcile Kafka deliveries to committed PostgreSQL changes before Volume upload."""

import hashlib
import json
from collections import Counter

from services.network import SITES, TOPIC, parse

CURSOR = "live-cursor.bin"


def reconcile(rows, start):
    counts = Counter()
    records = []
    for expected, (pos, raw, status, payload, occupied, staffed) in enumerate(rows, start):
        change = parse(bytes(raw))
        if (
            pos != expected
            or status not in ("applied", "duplicate")
            or payload != change.model_dump(mode="json")
        ):
            raise ValueError("Unreconciled Kafka delivery")
        if (
            change.hospital_id not in SITES
            or staffed != 10
            or occupied is None
            or not 0 <= occupied <= staffed
        ):
            raise ValueError("Unreconciled occupancy")
        counts[change.hospital_id] += 1
        records.append(
            json.dumps(
                {
                    "offset": pos,
                    "status": status,
                    "event": payload,
                    "occupied": occupied,
                    "staffed": staffed,
                },
                sort_keys=True,
            )
        )
    data = ("\n".join(records) + "\n").encode()
    manifest = {
        "topic": TOPIC,
        "partition": 0,
        "start": start,
        "end": start + len(records) - 1,
        "deliveries": len(records),
        "by_hospital": dict(counts),
        "sha256": hashlib.sha256(data).hexdigest(),
    }
    return data, json.dumps(manifest, sort_keys=True).encode()


def export():
    from deployment.bootstrap import connect
    from deployment.client import HOME, client, load, store
    from deployment.dashboard import config
    from deployment.network import put

    with connect("desktop_writer") as db:
        if not db.execute(
            "SELECT pg_try_advisory_lock(hashtext('careops-live-export'))"
        ).fetchone()[0]:
            raise RuntimeError("Export already running")
        checkpoint = load(CURSOR) if (HOME / CURSOR).exists() else 0
        offset = checkpoint["start"] if isinstance(checkpoint, dict) else checkpoint
        stop = db.execute(
            "SELECT coalesce(max(pos)+1,0) FROM co.deliveries WHERE topic=%s AND part=0", (TOPIC,)
        ).fetchone()[0]
        if offset > stop:
            raise ValueError("Local history regressed")
        if offset == stop:
            return
        w = client()
        root = f"/Volumes/workspace/{config(w)['schema']}/landing/live/v1"
        while offset < stop:
            bound = (
                checkpoint["stop"] if isinstance(checkpoint, dict) else min(stop, offset + 10000)
            )
            if not offset < bound <= stop:
                raise ValueError("Invalid pending export")
            store(CURSOR, {"start": offset, "stop": bound})
            rows = db.execute(
                """WITH batch AS MATERIALIZED (
                  SELECT pos,raw,outcome,convert_from(raw,'UTF8')::jsonb AS body
                  FROM co.deliveries WHERE topic=%s AND part=0 AND pos>=%s AND pos<%s ORDER BY pos LIMIT 10000)
                SELECT d.pos,d.raw,d.outcome,e.payload,c.occupied,c.staffed FROM batch d
                LEFT JOIN co.events e ON e.site=d.body->>'hospital_id' AND e.event_id=d.body->>'event_id'
                LEFT JOIN co.changes c ON c.site=e.site AND c.event_id=e.event_id ORDER BY d.pos""",
                (TOPIC, offset, bound),
            ).fetchall()
            if len(rows) != bound - offset:
                raise ValueError("Gap in local history")
            data, manifest = reconcile(rows, offset)
            folder = f"{root}/{offset:012}-{rows[-1][0]:012}"
            put(w, folder + "/events.jsonl", data)
            put(w, folder + "/manifest.json", manifest)
            offset += len(rows)
            checkpoint = offset
            store(CURSOR, offset)
            print("Volume verified through offset", offset - 1, flush=True)


if __name__ == "__main__":
    export()
