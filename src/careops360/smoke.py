import json
from pathlib import Path
from time import perf_counter
from uuid import uuid4

from pydantic import ValidationError
from pydantic_settings import SettingsError

from careops360.common.exceptions import Failure
from careops360.common.logging import emit, make_logger
from careops360.config.settings import Settings
from careops360.contracts.admission import Admission


def unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    """Reject ambiguous input before any object becomes a dictionary."""
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON property")
        result[key] = value
    return result


def run(path: Path, settings: Settings | None = None) -> int:
    start = perf_counter()
    run_id = str(uuid4())
    result: dict[str, object] = {"run_id": run_id}
    count = 0
    failure = None
    try:
        settings = settings or Settings()
    except (ValidationError, SettingsError, OSError, ValueError):
        print(
            json.dumps(
                {
                    "run_id": run_id,
                    "status": "FAILED",
                    "error": Failure.CONFIG,
                    "records_read": 0,
                    "records_valid": 0,
                    "records_rejected": 0,
                    "duration_ms": round((perf_counter() - start) * 1000, 3),
                }
            )
        )
        return 2

    logger = make_logger(settings)
    emit(logger, settings, run_id, "STARTED")
    try:
        data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
        count = 1
        if not isinstance(data, dict):
            failure = Failure.STRUCTURE
        else:
            admission = Admission.model_validate(data)
            result.update(
                hospital_id=admission.hospital_id,
                event_time_utc=admission.occurred_at.isoformat().replace("+00:00", "Z"),
                reporting_date=admission.reporting_date(settings.reporting_timezone).isoformat(),
            )
    except FileNotFoundError:
        failure = Failure.MISSING
    except OSError:
        failure = Failure.ACCESS
    except (ValidationError, OverflowError):
        failure = Failure.CONTRACT
    except (ValueError, RecursionError):
        failure = Failure.JSON

    duration = round((perf_counter() - start) * 1000, 3)
    if failure:
        result["error"] = failure
    result.update(
        status="FAILED" if failure else "SUCCESS",
        records_read=count,
        records_valid=int(failure is None),
        records_rejected=count if failure else 0,
        duration_ms=duration,
    )
    emit(logger, settings, run_id, "FAILED" if failure else "SUCCESS", count, duration, failure)
    print(json.dumps(result))
    return 1 if failure else 0
