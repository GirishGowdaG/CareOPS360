"""Recover pending manifests in order. Only local Delta tables are updated."""

import argparse
import json
import time
from datetime import UTC, datetime
from pathlib import Path

from pipeline.extract import parse, verify
from pipeline.release import current, release


def execute(stage, lake, apply=False):
    settings = parse((stage / "settings.json").read_bytes())
    controls = parse((stage / "controls.json").read_bytes())
    for batch, expected in enumerate(controls, 1):
        manifest = stage / f"batch-{batch}.json"
        raw = verify(manifest)
        print(json.dumps({"stage": "checked", "batch": batch, "rows": len(raw), "apply": apply}))
        if not apply:
            continue
        lake.mkdir(parents=True, exist_ok=True)
        if batch < current(lake)["batch"]:
            continue
        start = time.monotonic()
        result = "failed"
        try:
            state = release(lake, manifest, settings, expected)
            if state["batch"] != batch:
                raise ValueError("pointer readback")
            result = "published"
        finally:
            with (lake / "audit.jsonl").open("a", encoding="utf8") as log:
                log.write(
                    json.dumps(
                        {
                            "batch": batch,
                            "time": datetime.now(UTC).isoformat(),
                            "rows": len(raw),
                            "result": result,
                            "elapsed": round(time.monotonic() - start, 3),
                        }
                    )
                    + "\n"
                )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", type=Path)
    parser.add_argument("lake", type=Path)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    execute(args.stage, args.lake, args.apply)
