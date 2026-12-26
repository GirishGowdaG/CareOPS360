import json
from contextlib import redirect_stderr
from datetime import datetime, timedelta
from io import StringIO
from unittest import TestCase

from careops360.common.logging import emit, make_logger
from careops360.config.settings import Settings


class LoggingTests(TestCase):
    def test_one_handler_per_run(self):
        settings = Settings(_env_file=None, log_level="INFO")
        with redirect_stderr(StringIO()) as output:
            for run_id in ["first", "second"]:
                logger = make_logger(settings)
                self.assertEqual(len(logger.handlers), 1)
                emit(logger, settings, run_id, "STARTED")
                emit(logger, settings, run_id, "SUCCESS", 1, 2.0)
        logs = list(map(json.loads, output.getvalue().splitlines()))
        self.assertEqual([x["run_id"] for x in logs], ["first", "first", "second", "second"])
        for item in logs:
            self.assertEqual(datetime.fromisoformat(item["timestamp"]).utcoffset(), timedelta(0))
            self.assertEqual(item["level"], "INFO")
            self.assertEqual(
                set(item),
                {
                    "timestamp",
                    "level",
                    "application",
                    "environment",
                    "module",
                    "event",
                    "message",
                    "run_id",
                    "status",
                    "record_count",
                    "duration_ms",
                },
            )

    def test_threshold(self):
        settings = Settings(_env_file=None, log_level="WARNING")
        with redirect_stderr(StringIO()) as output:
            emit(make_logger(settings), settings, "run", "STARTED")
        self.assertEqual(output.getvalue(), "")
