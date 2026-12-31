"""Full snapshots for files and REST, append-only positions for the lab topic."""

import csv
import hashlib
import io
import json
import time
from base64 import b64encode
from datetime import date

from careops360.batch import SOURCES, stage
from careops360.ward import unique_keys


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def parse(raw):
    return json.loads(raw, object_pairs_hook=unique_keys)


def movements(port):
    import httpx

    output = []
    token = 0
    total = None
    with httpx.Client(trust_env=False, timeout=4) as client:
        for _ in range(1000):
            for attempt in range(3):
                try:
                    response = client.get(
                        f"http://127.0.0.1:{int(port)}/stock", params={"after": token}
                    )
                    if response.status_code < 500 and response.status_code != 429:
                        break
                    response.raise_for_status()
                except (httpx.TransportError, httpx.HTTPStatusError):
                    if attempt == 2:
                        raise
                    time.sleep(0.1 * (2**attempt))
            response.raise_for_status()
            page = parse(response.content)
            if total is None:
                total = page["total"]
            if page["total"] != total or page["start"] != token or not page["rows"]:
                raise ValueError("inconsistent page")
            output.extend(page["rows"])
            if page["next"] is None:
                if len(output) != total:
                    raise ValueError("missing rows")
                return output
            if page["next"] != len(output):
                raise ValueError("repeated or missing page")
            token = page["next"]
    raise ValueError("pagination limit")


def rows(source, body):
    if source == "csv":
        reader = csv.DictReader(io.StringIO(body.decode("utf8")))
        if not reader.fieldnames or len(set(reader.fieldnames)) != len(reader.fieldnames):
            raise ValueError("bad CSV header")
        return list(reader)
    data = parse(body)
    if not isinstance(data, list):
        raise TypeError("array required")
    return data


def extract(db, root, source_dir, port, batch, day, previous, through=None):
    manifest = root / f"batch-{batch}.json"
    if manifest.exists():
        verify(manifest)
        if any(e["business_date_ist"] != day.isoformat() for e in parse(manifest.read_bytes())):
            raise ValueError("batch date changed")
        return manifest
    with db.transaction():
        db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        patients = [
            {"position": seq, "site": site, "patient": pid, "deleted": deleted}
            for seq, site, pid, deleted in db.execute(
                "SELECT seq,site,patient,deleted FROM source_patients ORDER BY seq"
            )
        ]
        deliveries = []
        for topic, part, pos, raw, outcome in db.execute(
            "SELECT topic,part,pos,raw,outcome FROM co.deliveries WHERE pos<=coalesce(%s::bigint,pos) ORDER BY topic,part,pos",
            (through,),
        ):
            if (
                topic != "careops360.stays.v1"
                or part != 0
                or pos != len(deliveries)
                or outcome == "received"
            ):
                raise ValueError("delivery gap or unexpected partition")
            deliveries.append(
                {
                    "topic": topic,
                    "partition": part,
                    "offset": pos,
                    "raw": b64encode(bytes(raw)).decode(),
                    "outcome": outcome,
                }
            )
    files = {
        "postgres": encode(patients),
        "events": encode(deliveries),
        "csv": (source_dir / "clinical.csv").read_bytes(),
        "json": (source_dir / "finance.json").read_bytes(),
        "rest": encode(movements(port)),
    }
    controls = {}
    for name, body in files.items():
        data = rows(name, body)
        if not data:
            raise ValueError("empty input")
        high = {"events": len(deliveries) - 1, "postgres": patients[-1]["position"]}.get(
            name, batch
        )
        low = previous.get(name, -1 if name == "events" else 0)
        total = sum(r["paise"] for r in data if r.get("kind") == "invoice")
        controls[name] = (body, len(data), low, high, total)
    return stage(root, batch, day, controls)


def verify(manifest):
    items = parse(manifest.read_bytes())
    if len(items) != 5 or {x["source_id"] for x in items} != SOURCES:
        raise ValueError("source set")
    output = []
    for item in items:
        name = item["source_id"]
        day = date.fromisoformat(item["business_date_ist"])
        batch = int(item["batch_id"])
        target = manifest.parent / name / day.isoformat() / str(batch) / "payload"
        if (
            item["path"] != target.relative_to(manifest.parent).as_posix()
            or manifest.name != f"batch-{batch}.json"
        ):
            raise ValueError("unexpected location")
        body = target.read_bytes()
        if hashlib.sha256(body).hexdigest() != item["sha256"] or len(body) != item["byte_count"]:
            raise ValueError("file checksum")
        data = rows(name, body)
        if len(data) != item["row_count"] or item["schema_version"] != 1:
            raise ValueError("file controls")
        for ordinal, row in enumerate(data, 1):
            output.append(
                {
                    "source": name,
                    "path": item["path"],
                    "digest": item["sha256"],
                    "batch": batch,
                    "ordinal": ordinal,
                    "raw": encode(row).decode(),
                    "ingested": item["produced_at_utc"],
                }
            )
    return output
