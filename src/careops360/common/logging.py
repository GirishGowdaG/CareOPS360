import json
import logging
from datetime import UTC, datetime
from typing import Literal

from careops360.common.exceptions import Failure
from careops360.config.settings import Settings


def make_logger(settings: Settings) -> logging.Logger:
    logger = logging.getLogger("careops360.smoke")
    logger.setLevel(settings.log_level)
    for handler in logger.handlers[:]:
        logger.removeHandler(handler)
        handler.close()
    logger.propagate = False
    logger.addHandler(logging.StreamHandler())
    return logger


def emit(
    logger: logging.Logger,
    settings: Settings,
    run_id: str,
    status: Literal["STARTED", "SUCCESS", "FAILED"],
    count: int = 0,
    duration_ms: float = 0,
    failure: Failure | None = None,
) -> None:
    level = logging.ERROR if failure else logging.INFO
    logger.log(
        level,
        json.dumps(
            {
                "timestamp": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
                "level": logging.getLevelName(level),
                "application": settings.app_name,
                "environment": settings.app_env,
                "module": "smoke",
                "event": "admission_validation",
                "message": failure
                or ("Validation started" if status == "STARTED" else "Admission valid"),
                "run_id": run_id,
                "status": status,
                "record_count": count,
                "duration_ms": duration_ms,
            }
        ),
    )
