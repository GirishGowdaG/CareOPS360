import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from pydantic import ValidationError

from careops360.config.settings import Settings


class SettingsTests(TestCase):
    @patch.dict(os.environ, clear=True)
    def test_defaults_and_precedence(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / ".env"
            defaults = Settings(_env_file=None)
            self.assertEqual(defaults.default_hospital_id, "H01")
            self.assertEqual(defaults.reporting_timezone, "Asia/Kolkata")
            self.assertTrue(defaults.synthetic_data_only)
            path.write_text("LOG_LEVEL=DEBUG\n", encoding="utf8")
            self.assertEqual(Settings(_env_file=path).log_level, "DEBUG")
            os.environ["LOG_LEVEL"] = "ERROR"
            self.assertEqual(Settings(_env_file=path).log_level, "ERROR")
            self.assertEqual(Settings(_env_file=path, log_level="INFO").log_level, "INFO")

    def test_bad_settings(self):
        for key, value in [
            ("DEFAULT_HOSPITAL_ID", "H00"),
            ("APP_ENV", "invalid"),
            ("LOG_LEVEL", "secret-marker"),
            ("REPORTING_TIMEZONE", "No/SuchZone"),
            ("SYNTHETIC_DATA_ONLY", "false"),
        ]:
            with self.subTest(key=key), patch.dict(os.environ, {key: value}, clear=True):
                with self.assertRaises(ValidationError) as error:
                    Settings(_env_file=None)
                self.assertNotIn("secret-marker", str(error.exception))
