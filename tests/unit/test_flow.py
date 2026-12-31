import json
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from careops360.batch import SOURCES, Snapshot, reconcile, stage
from careops360.forecast_contract import validate_scores
from careops360.ward import Ward, decode

EXAMPLE = json.loads((Path(__file__).parents[2] / "examples/H01_admission.json").read_text())
BEDS = {f"B{i:02}" for i in range(1, 11)}


def event(i=9, v=1, kind="ADMIT", bed=None, **extra):
    return decode(
        json.dumps(
            dict(
                EXAMPLE,
                event_id=f"EV-H01-{i:03}-{v:02}",
                encounter_id=f"ENC-{i:03}",
                event_type=kind,
                source_version=v,
                bed_id=bed or f"B{i:02}",
                **extra,
            )
        ).encode()
    )


class FlowTests(TestCase):
    def test_h01(self):
        w = Ward("H01", BEDS)
        for i in range(1, 9):
            self.assertEqual(w.apply(event(i)), "applied")
        self.assertEqual(w.occupied, 8)
        self.assertEqual(w.apply(event()), "applied")
        self.assertEqual(w.occupied, 9)
        self.assertEqual(w.apply(event()), "duplicate")
        self.assertEqual(w.apply(event(bed="B10")), "conflict")
        self.assertEqual(w.apply(event(10, bed="B09")), "occupied")
        self.assertEqual(w.apply(event(10)), "applied")
        self.assertEqual(w.apply(event(9, 2, "DISCHARGE", "B10")), "wrong bed")
        close = event(9, 2, "DISCHARGE")
        self.assertEqual(w.apply(close), "applied")
        self.assertEqual(w.apply(close), "duplicate")
        self.assertEqual(w.apply(event()), "duplicate")
        self.assertEqual(w.occupied, 9)
        self.assertIsNone(w.stays["ENC-009"].bed)
        self.assertEqual(w.stays["ENC-010"].bed, "B10")
        self.assertEqual(w.alerts, ["EV-H01-009-01"])
        self.assertEqual(w.apply(event(9, 3, "DISCHARGE")), "closed")
        self.assertEqual(w.apply(event(9, 4, "DISCHARGE")), "gap")
        self.assertEqual(w.apply(event(11)), "unknown bed")
        with self.assertRaises(ValueError):
            Ward("H02", BEDS).apply(event())

    def test_input(self):
        for raw in [b'{"a":1,"a":2}', b'{"extra":{"x":1,"x":2}}']:
            with self.assertRaisesRegex(ValueError, "duplicate property"):
                decode(raw)
        for args in [(9, 2, "ADMIT"), (9, 2, "TRANSFER"), (9, 1, "ADMIT", "B00")]:
            with self.assertRaises(ValueError):
                event(*args)
        with self.assertRaises(ValueError):
            decode(json.dumps(dict(EXAMPLE, source_version=2)).encode())

    def test_reconcile(self):
        start = event()
        move = event(9, 2, "TRANSFER", "B10", previous_bed="B09")
        csv = Snapshot(
            hospital_id="H01",
            encounter_id="ENC-009",
            bed="B09",
            admitted=start.occurred_at,
            changed=start.occurred_at,
            status="ADMITTED",
            version=1,
        )
        other = csv.model_copy(update={"bed": "B10"})
        for events, rows, want in [
            ([start], [csv], 1),
            ([start], [], 0),
            ([], [csv], 0),
            ([move, start], [csv], 2),
            ([start], [other], 0),
            ([start] * 2, [csv] * 2, 1),
            ([move], [csv], 0),
            ([start, event(bed="B10")], [csv], 0),
            ([start], [csv, other], 0),
            ([start, event(9, 3, "DISCHARGE")], [csv], 0),
        ]:
            with self.subTest(expected=want):
                result = reconcile(events, rows, BEDS)
                self.assertEqual([r.version for r in result.confirmed], [want] if want else [])
                self.assertEqual(bool(result.held), not want)

    def test_manifest(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            inputs = {k: (b"abc", 1, 0, 1, 0) for k in SOURCES}
            day = date(2026, 4, 6)
            path = stage(root, 1, day, inputs)
            self.assertEqual(path, stage(root, 1, day, inputs))
            self.assertEqual(len(json.loads(path.read_text())), 5)
            for replacement in [(b"abc", 2, 0, 1, 0), (b"xyz", 1, 0, 1, 0), (b"", 0, 2, 1, 0)]:
                with self.assertRaises(ValueError):
                    stage(root, 1, day, dict(inputs, rest=replacement))
            with self.assertRaises(ValueError):
                stage(root, 1, day, {})

    def test_forecast(self):
        today = date(2026, 4, 6)
        values = [
            (f"H{s:02}", today + timedelta(days=h), 1.0) for s in range(1, 11) for h in range(1, 8)
        ]
        validate_scores(values, today)
        for rows in [values[:-1], values * 2, [("H01", today, float("nan"))]]:
            with self.assertRaises(ValueError):
                validate_scores(rows, today)
