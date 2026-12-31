"""One deterministic synthetic hospital day, independent of the live Kafka demonstration."""

import hashlib
import math
from base64 import b64encode
from datetime import datetime, timedelta

from pipeline.extract import encode
from pipeline.release import IST, build, validate

SITES = tuple(f"H{i:02}" for i in range(1, 11))
DAY = timedelta(days=1)


def demand(site, day):
    if site not in SITES:
        raise ValueError("unknown site")
    noise = hashlib.sha256(f"{site}/{day}/v1".encode()).digest()[0] % 5
    return 9 + int(site[1:]) + noise + (3 if day.weekday() < 5 else 0)


def generate(site, day):
    n = demand(site, day)
    phase = int(site[1:]) + day.toordinal()
    active = 6 + phase % 5
    start = datetime.combine(day, datetime.min.time(), tzinfo=IST)
    events = []
    rows = []
    patients = []
    for i in range(1, n + 1):
        key = f"ENC-{i:03}"
        bed = f"B{(i - 1) % 10 + 1:02}"
        admitted = start + timedelta(minutes=i * 35)
        patients.append({"position": i, "patient": f"P{i}", "site": site, "deleted": False})
        rows.append(
            {
                "site": site,
                "kind": "stay",
                "id": key,
                "time": admitted.isoformat(),
                "changed": admitted.isoformat(),
                "bed": bed,
                "version": 1,
                "status": "ADMITTED",
            }
        )
        for version in [1, 2] if i <= n - active else [1]:
            when = admitted + timedelta(minutes=(version - 1) * 90)
            event = {
                "hospital_id": site,
                "event_id": f"EV-{site}-{i:03}-{version:02}",
                "encounter_id": key,
                "source_version": version,
                "bed_id": bed,
                "event_type": "ADMIT" if version == 1 else "DISCHARGE",
                "occurred_at": when.isoformat(),
            }
            events.append({"raw": b64encode(encode(event)).decode(), "outcome": "applied"})
    for i in range(1, 6):
        rows.append(
            {
                "site": site,
                "kind": "lab",
                "id": f"L{i}",
                "time": start.isoformat(),
                "changed": (start + timedelta(hours=i, minutes=phase % 6 * 10)).isoformat(),
            }
        )
    paid = 1000 * (72 + phase % 23)
    finance = [
        {"kind": "invoice", "invoice": "I", "eligible": True, "paise": 100000},
        {"kind": "payment", "settled": True, "refund": False, "paise": paid},
        {"kind": "allocation", "payment": "1", "invoice": "I", "paise": paid},
    ]
    finance.extend(
        {
            "kind": "claim",
            "insurer": "INS1",
            "decision": "rejected" if i < phase % 4 else "approved",
        }
        for i in range(10)
    )
    return {
        "postgres": patients,
        "csv": rows,
        "events": events,
        "json": [dict(r, id=str(i), site=site, day=str(day)) for i, r in enumerate(finance)],
        "rest": [
            {
                "site": site,
                "id": "M",
                "item": "X",
                "location": "A",
                "day": str(day),
                "qty": -2 if phase % 11 == 0 else -1,
            }
        ],
    }


def calculate(data, day, *, collect=None):
    if set(data) != set(SITES):
        raise ValueError("incomplete network")
    result = {}
    for site, feeds in data.items():
        if feeds != generate(site, day):
            raise ValueError("unexpected synthetic snapshot")
        refs = [
            {"source": source, "raw": encode(row).decode()}
            for source, rows in feeds.items()
            for row in rows
        ]
        groups, bad = validate(refs, site)
        if bad:
            raise ValueError("invalid records")
        n = len(groups["postgres"])
        settings = {
            "departments": [
                {"site": site, "id": "D01", "name": "Operations", "start": "2020-01-01"},
                {"site": site, "id": "D01", "name": "Hospital operations", "start": "2026-07-01"},
            ],
            "assignments": {f"ENC-{i:03}": f"P{i}" for i in range(1, n + 1)},
            "openings": [{"item": "X", "location": "A", "qty": 2}],
        }
        tables = build(groups, day, settings, site)
        stays = tables["fact_encounters"]
        if len(stays) != n or any(x["day"] != str(day) for x in stays):
            raise ValueError("admission reconciliation")
        if collect is not None:
            collect[site] = tables
        result[site] = {**tables["metrics"][0], "admissions": n, "source_rows": len(refs)}
    return result


def verify_scores(scores, day):
    expected = {(site, h, str(day + h * DAY)) for site in SITES for h in range(1, 8)}
    if len(scores) != 70 or {(r["site"], r["horizon"], r["day"]) for r in scores} != expected:
        raise ValueError("expected seven dates per hospital")
    if len({r["model"] for r in scores}) != 1 or any(
        r["cutoff"] != str(day) or not math.isfinite(r["forecast"]) or r["forecast"] < 0
        for r in scores
    ):
        raise ValueError("invalid forecast")
