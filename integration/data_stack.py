"""A disposable database populated by real_stack, followed by two frozen H01 exports."""

import csv
import json
import os
import threading
from datetime import date
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, urlparse

import psycopg

from pipeline.extract import encode, extract, parse, verify
from pipeline.release import current, promote, read, release, validate


class Pharmacy(BaseHTTPRequestHandler):
    attempts = 0

    def do_GET(self):
        type(self).attempts += 1
        if self.attempts == 1:
            self.send_error(503)
            return
        index = int(parse_qs(urlparse(self.path).query)["after"][0])
        row = {
            "site": "H01",
            "id": str(index),
            "item": "X",
            "location": "A",
            "qty": [-2, 1][index],
            "day": "2026-04-06",
            "reorder": 3,
        }
        self.send_response(200)
        self.end_headers()
        self.wfile.write(
            encode({"rows": [row], "total": 2, "start": index, "next": 1 if index == 0 else None})
        )


def rejected(error, fn, *args):
    try:
        fn(*args)
    except error:
        return
    raise AssertionError("expected safe refusal")


def feeds(root, batch):
    with (root / "clinical.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["kind", "site", "id", "time", "changed", "bed", "version", "status"])
        for i in range(1, 9 + batch):
            stamp = f"2026-04-06T09:0{i}:00+05:30" if i < 9 else f"2026-04-06T10:0{i - 9}:00+05:30"
            writer.writerow(["stay", "H01", f"ENC-{i:03}", stamp, stamp, f"B{i:02}", 1, "ADMITTED"])
        for i in range(1, 6):
            writer.writerow(
                [
                    "lab",
                    "H01",
                    f"L{i}",
                    "2026-04-06T10:00:00+05:30",
                    f"2026-04-06T{10 + i}:00:00+05:30",
                    "",
                    "",
                    "",
                ]
            )
    finance = [
        {"kind": "invoice", "invoice": "I", "eligible": True, "paise": 100000},
        {"kind": "payment", "settled": True, "refund": False, "paise": 80000},
        {"kind": "allocation", "payment": "1", "invoice": "I", "paise": 80000},
    ]
    finance.extend(
        {
            "kind": "claim",
            "insurer": "INS1",
            "decision": "rejected" if i < 2 else "approved" if i < 10 else "pending",
        }
        for i in range(11)
    )
    (root / "finance.json").write_bytes(
        encode([dict(r, id=str(i), site="H01", day="2026-04-06") for i, r in enumerate(finance)])
    )


def exercise(db, root, port):
    db.execute(
        "CREATE TEMP TABLE source_patients AS SELECT i seq,'H01' site,'P'||i patient,false deleted FROM generate_series(1,10) i"
    )
    settings = {
        "departments": [
            {"site": "H01", "id": "D01", "name": name, "start": start}
            for name, start in [("A", "2026-01-01"), ("B", "2026-04-06")]
        ],
        "assignments": {f"ENC-{i:03}": f"P{i}" for i in range(1, 11)},
        "openings": [{"item": "X", "location": "A", "qty": 2}],
    }
    controls = parse(Path("examples/release_controls.json").read_bytes())
    lake = root / "lake"
    for batch in (1, 2):
        expected = controls[batch - 1]
        feeds(root, batch)
        prior = current(lake)
        args = (
            db,
            root,
            root,
            port,
            batch,
            date(2026, 4, 6),
            json.loads(prior["bounds"]),
            [9, 12][batch - 1],
        )
        manifest = extract(*args)
        before = manifest.read_bytes()
        rejected(InterruptedError, release, lake, manifest, settings, expected, "bronze")
        assert extract(*args).read_bytes() == before
        assert current(lake) == prior
        rejected(ValueError, release, lake, manifest, settings, dict(expected, paise=1))
        assert current(lake) == prior
        rejected(InterruptedError, release, lake, manifest, settings, expected, "before")
        assert current(lake) == prior
        rejected(InterruptedError, release, lake, manifest, settings, expected, "after")
        active = release(lake, manifest, settings, expected)
        assert active == current(lake)
        folder = lake / active["digest"]
        bronze = read(folder / "bronze")
        assert len(bronze) == sum(expected["rows"].values())
        assert all(
            r["path"] and r["ordinal"] and r["ingested"] and r["batch"] == batch for r in bronze
        )
        stays = read(folder / "fact_encounters")
        assert len(stays) == expected["stays"] and all(s["department_sk"] == 2 for s in stays)
        assert next(s for s in stays if s["encounter_id"] == "ENC-009")["version"] == batch
        (metrics,) = read(folder / "metrics")
        assert (
            metrics["occupancy"] == 0.9
            and metrics["collection"] == 0.8
            and metrics["p90_hours"] == 4.6
        )
        rejected(ValueError, promote, lake, batch + 2, batch - 1, "invalid", {})
        assert current(lake) == active
        print("PASS release", batch, len(bronze), len(stays), active["bounds"])
    bad = [
        dict(bronze[0], source="json", raw=encode(r).decode())
        for r in [{"site": "H99"}, {"site": "H01", "day": "2026-02-30"}]
    ]
    assert len(validate(bad)[1]) == 2
    # Keep invalid input isolated in its own next batch and verify durable quarantine.
    invalid = root / "invalid"
    invalid.mkdir()
    feeds(invalid, 2)
    (invalid / "finance.json").write_bytes(encode([parse(r["raw"]) for r in bad]))
    candidate = extract(
        db, invalid, invalid, port, 3, date(2026, 4, 6), json.loads(active["bounds"]), 12
    )
    rejected(ValueError, release, lake, candidate, settings, expected)
    assert current(lake) == active
    (quarantine,) = lake.glob("*/quarantine")
    assert len(read(quarantine)) == 2
    assert all(row["reason"] for row in read(quarantine))
    copy = root / "corrupted"
    import shutil

    copy.mkdir()
    for item in parse(before):
        path = copy / item["path"]
        path.parent.mkdir(parents=True)
        shutil.copyfile(root / item["path"], path)
    (copy / manifest.name).write_bytes(before)
    path.write_bytes(b"corrupt")
    rejected(ValueError, verify, copy / manifest.name)
    assert current(lake) == active
    from integration.predictions import exercise_forecast
    from pipeline.publish import publish

    scores = exercise_forecast(lake, active)
    reports = publish(db, lake, active, scores)
    assert publish(db, lake, active, scores) == reports
    rejected(ValueError, publish, db, lake, active, scores[:-70])
    assert db.execute(
        "SELECT count(*) FROM co.reports WHERE release_id=%s", (active["digest"],)
    ).fetchone() == (7,)


def main():
    if os.getenv("CAREOPS_ISOLATED_TEST") != "1":
        raise SystemExit("fresh runner required")
    with (
        TemporaryDirectory() as folder,
        HTTPServer(("127.0.0.1", 0), Pharmacy) as server,
        psycopg.connect(
            host="127.0.0.1",
            port=15432,
            dbname="careops",
            user="postgres",
            password=os.environ["PG_BOOTSTRAP_PASSWORD"],
            autocommit=True,
        ) as db,
    ):
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            exercise(db, Path(folder), server.server_port)
        finally:
            server.shutdown()


if __name__ == "__main__":
    main()
