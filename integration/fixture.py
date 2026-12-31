import csv

from pipeline.extract import encode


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


def config():
    settings = {
        "departments": [
            {"site": "H01", "id": "D01", "name": name, "start": start}
            for name, start in [("A", "2026-01-01"), ("B", "2026-04-06")]
        ],
        "assignments": {f"ENC-{i:03}": f"P{i}" for i in range(1, 11)},
        "openings": [{"item": "X", "location": "A", "qty": 2}],
    }
    return settings
