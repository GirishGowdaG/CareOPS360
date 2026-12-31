import json
from datetime import date

import pytest

from careops360.batch import Snapshot, reconcile
from careops360.ward import decode
from pipeline.warehouse import balances, elapsed, kpis, periods, resolve


def test_measures():
    beds = [{"occupied": i < 9, "staffed": True} for i in range(10)]
    stays = [
        {"admitted": "2026-04-01T00:00Z", "changed": f"2026-04-0{i}T00:00Z", "status": "DISCHARGED"}
        for i in (2, 3)
    ]
    tests = [
        {"ordered": "2026-04-01T00:00Z", "completed": f"2026-04-01T0{i}:00Z"} for i in range(1, 6)
    ]
    finance = [{"kind": "invoice", "id": "line", "invoice": "a", "eligible": True, "paise": 100000}]
    for i, amount in enumerate([90000, -10000]):
        finance.extend(
            [
                {
                    "kind": "payment",
                    "id": i,
                    "paise": amount,
                    "settled": True,
                    "refund": amount < 0,
                },
                {"kind": "allocation", "invoice": "a", "payment": i, "id": i, "paise": amount},
            ]
        )
    finance.extend(
        {
            "kind": "claim",
            "id": i,
            "decision": "rejected" if i < 2 else "approved" if i < 10 else "pending",
        }
        for i in range(11)
    )
    stock = [{"closing": int(i >= 3)} for i in range(60)]
    assert kpis(beds, stays, finance, tests, stock) == {
        "occupancy": 0.9,
        "stay_days": 1.5,
        "collection": 0.8,
        "rejection": 0.2,
        "median_hours": 3,
        "p90_hours": 4.6,
        "stock_out": 0.05,
    }
    assert set(kpis([], [], [], [], []).values()) == {None}
    assert kpis([], [], [], [], [{"closing": None}])["stock_out"] is None
    with pytest.raises(ValueError):
        elapsed("2026-04-01T01:00Z", "2026-04-01T00:30Z")
    finance[2]["paise"] += 1
    with pytest.raises(ValueError):
        kpis([], [], finance, [], [])


def test_dimension():
    a = {"site": "H01", "id": "D01", "start": "2026-01-01", "name": "A"}
    b = dict(a, start="2026-04-06", name="B")
    history = periods([b, a, a])
    assert len(history) == 2
    assert resolve(history, "H01", "D01", "2026-04-05") == 1
    assert resolve(history, "H01", "D01", "2026-04-06") == 2
    with pytest.raises(ValueError):
        periods([a, dict(a, name="C")])
    with pytest.raises(ValueError):
        resolve(history + history, "H01", "D01", "2026-04-06")


def test_stock():
    a = {
        "site": "H01",
        "location": "A",
        "item": "X",
        "qty": -2,
        "transfer": "T",
        "id": "M1",
        "day": "2026-04-06",
    }
    b = dict(a, location="B", qty=2)
    openings = {("H01", "X", "A"): 2, ("H01", "X", "B"): 0}
    days = (date(2026, 4, 6), date(2026, 4, 7))
    moves, snap = balances(openings, [a, b, b], *days)
    assert len(moves) == 2 and [s["closing"] for s in snap] == [0, 2, 0, 2]
    for invalid in [[a], [a, b, dict(b, qty=1)]]:
        with pytest.raises(ValueError):
            balances(openings, invalid, *days)


def test_six_cases():
    line = {
        "event_id": "EV-H01-009-01",
        "hospital_id": "H01",
        "encounter_id": "ENC-009",
        "event_type": "ADMIT",
        "source_version": 1,
        "occurred_at": "2026-04-06T10:00:00+05:30",
        "bed_id": "B09",
    }
    admit = decode(json.dumps(line).encode())
    close = decode(
        json.dumps(
            dict(
                line,
                event_id="EV-H01-009-02",
                source_version=2,
                event_type="DISCHARGE",
                occurred_at="2026-04-06T11:00:00+05:30",
            )
        ).encode()
    )
    row = Snapshot(
        hospital_id="H01",
        encounter_id="ENC-009",
        admitted=admit.occurred_at,
        changed=admit.occurred_at,
        status="ADMITTED",
        version=1,
        bed="B09",
    )
    for events, records, n in [
        ([admit], [row], 1),
        ([admit], [], 0),
        ([], [row], 0),
        ([close, admit], [row], 2),
        ([admit], [row.model_copy(update={"bed": "B10"})], 0),
        ([admit] * 2, [row] * 2, 1),
    ]:
        result = reconcile(events, records, {"B09", "B10"})
        assert bool(result.held) == (n == 0)
        assert [s.version for s in result.confirmed] == ([n] if n else [])


def test_threshold_equality():
    from pathlib import Path

    from careops360.ward import Ward

    ward = Ward("H01", {f"B{i:02}" for i in range(1, 11)}, 80)
    lines = Path("examples/H01_flow.jsonl").read_bytes().splitlines()
    for raw in lines[:8]:
        assert ward.apply(decode(raw)) == "applied"
    assert not ward.alerts
    assert ward.apply(decode(lines[8])) == "applied"
    assert len(ward.alerts) == 1
