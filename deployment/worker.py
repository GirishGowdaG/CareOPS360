"""Task Scheduler entrypoint for the private project copy."""

import os
import sys
from pathlib import Path

base = Path(__file__).resolve().parents[1]
os.chdir(base)
sys.path[:0] = [str(base), str(base / "src")]


def execute():
    import logging

    from deployment.client import HOME

    if "--network" in sys.argv:
        from deployment.network import main
    else:
        from deployment.daily import main

    log = logging.getLogger("daily")
    log.setLevel(logging.INFO)
    handler = logging.FileHandler(HOME / "daily.log")
    handler.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
    log.addHandler(handler)
    log.info("Task started")
    try:
        main()
        if "--online" in sys.argv:
            from deployment.online import publish

            if "--network" in sys.argv and (HOME / "live-access.bin").exists():
                from deployment.ward_release import refresh

                publish(base / "hosted/app.js", refresh())
            else:
                publish(base / "hosted/app.js")
    except Exception as exc:  # noqa: BLE001 - scheduler receives a nonzero exit without private details
        log.error("Task failed %s", type(exc).__name__)
        return 1
    log.info("Task completed")
    return 0


if __name__ == "__main__":
    sys.exit(execute())
