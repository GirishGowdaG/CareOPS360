"""A fresh worker resumes a staged H01 release and races two candidate pointers."""

import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from deltalake.exceptions import DeltaError

from integration.cloud_fixture import prepare
from pipeline.extract import parse
from pipeline.release import current, promote, read, release


def exercise(root):
    race = root / "race"
    current(race)
    gate = Barrier(2)

    def attempt(tag):
        gate.wait(timeout=15)
        try:
            promote(race, 1, 0, tag, {"events": int(tag)})
            return True
        except (DeltaError, ValueError):
            return False

    with ThreadPoolExecutor(2) as pool:
        assert sum(pool.map(attempt, ["1", "2"])) == 1
    winner = current(race)
    assert int(winner["digest"]) == json.loads(winner["bounds"])["events"]

    stage = root / "recovery"
    lake = root / "resumed"
    prepare(stage)
    try:
        release(
            lake,
            stage / "batch-1.json",
            parse((stage / "settings.json").read_bytes()),
            parse((stage / "controls.json").read_bytes())[0],
            "bronze",
        )
    except InterruptedError:
        assert current(lake)["batch"] == 0
    else:
        raise AssertionError("interruption missing")
    cmd = [sys.executable, "-m", "pipeline.daily", str(stage), str(lake), "--apply"]

    def run_worker():
        worker = subprocess.run(cmd, check=False, timeout=90)
        if worker.returncode:
            raise RuntimeError(f"Daily worker exited with status {worker.returncode}")

    run_worker()
    pointer = current(lake)
    run_worker()
    assert pointer == current(lake) and pointer["batch"] == 2
    assert len(read(lake / pointer["digest"] / "fact_encounters")) == 10
    print("PASS concurrent control update and fresh-worker replay")
