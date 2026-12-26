import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from uuid import UUID

SAMPLE = Path(__file__).resolve().parents[2] / "examples/H01_admission.json"


class SmokeTests(TestCase):
    def setUp(self):
        temp = TemporaryDirectory(prefix="smoke case ")
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def invoke(self, path, code, **overrides):
        env = {
            key: val
            for key, val in os.environ.items()
            if key.lower()
            not in {
                "app_name",
                "app_env",
                "log_level",
                "synthetic_data_only",
                "reporting_timezone",
                "default_hospital_id",
            }
        }
        result = subprocess.run(
            [sys.executable, "-m", "careops360", "smoke", "--input", str(path)],
            check=False,
            cwd=self.folder,
            env={**env, **overrides},
            capture_output=True,
            text=True,
            timeout=20,
        )
        self.assertEqual(result.returncode, code, result.stderr)
        for secret in ["secret-marker", str(self.folder), "EV-H01", "ENC-009", "Traceback"]:
            self.assertNotIn(secret, result.stdout + result.stderr)
        summary = json.loads(result.stdout)
        UUID(summary["run_id"])
        self.assertGreaterEqual(summary["duration_ms"], 0)
        logs = list(map(json.loads, result.stderr.splitlines()))
        if code != 2:
            self.assertEqual(len(logs), 2)
            self.assertTrue(all(x["run_id"] == summary["run_id"] for x in logs))
            self.assertEqual(logs[-1]["level"], "ERROR" if code else "INFO")
        return summary

    def test_repeatable_read_only(self):
        original = SAMPLE.read_bytes()
        first = self.invoke(SAMPLE, 0)
        second = self.invoke(SAMPLE, 0)
        self.assertNotEqual(first["run_id"], second["run_id"])
        self.assertEqual(SAMPLE.read_bytes(), original)
        for row in [first, second]:
            self.assertEqual(row["status"], "SUCCESS")
            self.assertEqual(row["hospital_id"], "H01")
            self.assertEqual(row["event_time_utc"], "2026-04-06T04:30:00Z")
            self.assertEqual(row["reporting_date"], "2026-04-06")
            self.assertEqual(
                (row["records_read"], row["records_valid"], row["records_rejected"]), (1, 1, 0)
            )

    def test_duplicate_properties_fail_before_validation(self):
        path = self.folder / "duplicate.json"
        for fragment in [
            '"hospital_id":"H02"',
            '"source_version":0',
            '"hospital_id":"H01"',
            '"nested":{"secret-marker":1,"secret-marker":2}',
            r'"hospital_\u0069d":"H02"',
        ]:
            with self.subTest(fragment=fragment):
                path.write_text(SAMPLE.read_text().replace("{", "{" + fragment + ",", 1))
                row = self.invoke(path, 1)
                self.assertEqual(row["error"], "Invalid JSON")
                self.assertEqual(row["status"], "FAILED")
                for field in ("records_read", "records_valid", "records_rejected"):
                    self.assertEqual(row[field], 0)

    def test_failures(self):
        path = self.folder / "secret-marker.json"
        self.assertEqual(self.invoke(path, 1)["error"], "Input file missing")
        self.assertEqual(self.invoke(self.folder, 1)["error"], "Cannot read input")
        for body, reason, rejected in [
            ("{", "Invalid JSON", 0),
            ("[]", "Expected one JSON object", 1),
            ('{"password":"secret-marker"}', "Invalid admission fields or timestamp", 1),
        ]:
            path.write_text(body)
            row = self.invoke(path, 1)
            self.assertEqual(row["error"], reason)
            self.assertEqual(row["records_rejected"], rejected)
            self.assertEqual(row["status"], "FAILED")
        self.assertEqual(
            self.invoke(SAMPLE, 2, LOG_LEVEL="secret-marker")["error"], "Invalid configuration"
        )
