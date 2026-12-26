import json
from pathlib import Path
from unittest import TestCase

from pydantic import ValidationError

from careops360.contracts.admission import Admission

SAMPLE = Path(__file__).resolve().parents[2] / "examples/H01_admission.json"


class AdmissionTests(TestCase):
    def setUp(self):
        self.row = json.loads(SAMPLE.read_text())

    def test_all_fields_required(self):
        for key in self.row:
            data = self.row.copy()
            del data[key]
            for invalid in (data, {**data, key: None}, {**data, key: " "}):
                with self.subTest(key=key), self.assertRaises(ValidationError):
                    Admission.model_validate(invalid)

    def test_bad_ids_type_and_schema(self):
        for key, value in [
            ("hospital_id", "H99"),
            ("hospital_id", "H02"),
            ("encounter_id", "009"),
            ("encounter_id", "ENC-010"),
            ("event_id", "EV-H02-009-01"),
            ("bed_id", "09"),
            ("event_type", "TRANSFER"),
            ("extra", "secret-marker"),
            ("event_id", "secret-marker"),
            *(("source_version", v) for v in (True, False, 1.0, 1.5, "1", 0, -1)),
        ]:
            with self.subTest(key=key, value=value):
                with self.assertRaises(ValidationError) as error:
                    Admission.model_validate({**self.row, key: value})
                self.assertNotIn("secret-marker", str(error.exception))

    def test_invalid_instant(self):
        for time in [
            "2026-02-30T10:00:00+05:30",
            "2026-02-29T01:00:00Z",
            "2026-04-31T02:00:00Z",
            "2026-04-06T10:00:00",
            "2026-04-06T24:00:00Z",
            "2026-04-06T10:00:00-04:60",
            "2026-04-06T10:00:00.012Z",
            123,
        ]:
            with self.subTest(time=time), self.assertRaises(ValidationError):
                Admission.model_validate({**self.row, "occurred_at": time})

    def test_instant_and_local_midnight(self):
        admission = Admission.model_validate(self.row)
        utc = Admission.model_validate({**self.row, "occurred_at": "2026-04-06T04:30:00Z"})
        self.assertEqual(admission, utc)
        self.assertEqual(admission.occurred_at.isoformat(), "2026-04-06T04:30:00+00:00")
        leap = Admission.model_validate({**self.row, "occurred_at": "2028-02-29T18:30:00Z"})
        self.assertEqual(str(leap.reporting_date()), "2028-03-01")
        self.assertEqual(str(leap.reporting_date("UTC")), "2028-02-29")
