"""Prepare portable H01 replay inputs. No live database exports or secrets."""

import hashlib
from base64 import b64encode
from datetime import date
from pathlib import Path
from zipfile import ZipFile

from careops360.batch import stage
from careops360.ward import decode
from integration.fixture import config, feeds
from pipeline.extract import encode, parse, verify
from pipeline.release import build, validate


def prepare(root):
    root.mkdir(exist_ok=False, parents=True)
    expected = parse(Path("examples/release_controls.json").read_bytes())
    (root / "settings.json").write_bytes(encode(config()))
    (root / "controls.json").write_bytes(encode(expected))
    patient = encode(
        [{"position": i, "site": "H01", "patient": f"P{i}", "deleted": False} for i in range(1, 11)]
    )
    stock = encode(
        [
            {
                "site": "H01",
                "id": str(i),
                "item": "X",
                "location": "A",
                "qty": q,
                "day": "2026-04-06",
                "reorder": 3,
            }
            for i, q in enumerate([-2, 1])
        ]
    )
    events = [
        {
            "topic": "careops360.stays.v1",
            "partition": 0,
            "offset": i,
            "outcome": "duplicate" if i in (9, 12) else "applied",
            "raw": b64encode(decode(line).canonical().encode()).decode(),
        }
        for i, line in enumerate(Path("examples/H01_flow.jsonl").read_bytes().splitlines())
    ]
    day = date(2026, 4, 6)
    for n in [1, 2]:
        feeds(root, n)
        data = {
            "postgres": patient,
            "csv": (root / "clinical.csv").read_bytes(),
            "json": (root / "finance.json").read_bytes(),
            "events": encode(events[: 10 if n == 1 else 13]),
            "rest": stock,
        }
        controls = {
            k: (
                body,
                expected[n - 1]["rows"][k],
                {"postgres": 0 if n == 1 else 10, "events": -1 if n == 1 else 9}.get(k, n - 1),
                {"postgres": 10, "events": 9 if n == 1 else 12}.get(k, n),
                100000 if k == "json" else 0,
            )
            for k, body in data.items()
        }
        manifest = stage(root, n, day, controls)
        groups, bad = validate(verify(manifest))
        assert not bad
        assert len(build(groups, day, config())["fact_encounters"]) == 8 + n
    with ZipFile(root / "core.zip", "w") as package:
        for name in [
            "pipeline/__init__.py",
            "pipeline/release.py",
            "pipeline/warehouse.py",
            "pipeline/extract.py",
            "src/careops360/__init__.py",
            "src/careops360/batch.py",
            "src/careops360/ward.py",
            "src/careops360/contracts/__init__.py",
            "src/careops360/contracts/admission.py",
        ]:
            package.write(name, name.removeprefix("src/"))
    print(
        "Prepared two controlled snapshots",
        hashlib.sha256((root / "core.zip").read_bytes()).hexdigest()[:12],
    )


if __name__ == "__main__":
    import sys

    prepare(Path(sys.argv[1]))
