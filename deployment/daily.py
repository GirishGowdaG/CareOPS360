"""Daily synthetic H01 transfer from a private desktop to the lab Volume and back."""

import hashlib
import io
import json
import logging
import os
import subprocess
import sys
import time
from base64 import b64encode
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from databricks.sdk.errors import NotFound
from databricks.sdk.service import jobs, workspace
from psycopg.types.json import Jsonb

from careops360.batch import stage
from careops360.ward import decode
from deployment.bootstrap import connect
from deployment.client import HOME, client, load, store
from deployment.dashboard import config
from integration.fixture import config as fixture_config
from integration.fixture import feeds
from pipeline.extract import encode, parse, verify
from pipeline.release import build, validate

IST = ZoneInfo("Asia/Kolkata")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def stack():
    cmd = [
        "docker",
        "compose",
        "--project-name",
        "careops360-pc",
        "--env-file",
        "infra/images.env",
        "-f",
        "infra/compose.yaml",
        "-f",
        "infra/desktop.yaml",
        "up",
        "--no-recreate",
        "--wait",
        "--wait-timeout",
        "150",
        "-d",
    ]
    if subprocess.run(["docker", "info"], capture_output=True, timeout=40, check=False).returncode:
        subprocess.run(["docker", "desktop", "start", "--timeout", "180"], check=True, timeout=210)
    subprocess.run(
        cmd,
        env=dict(os.environ, PG_BOOTSTRAP_PASSWORD=load("database.bin")),
        check=True,
        timeout=210,
    )


def snapshot(day):
    folder = HOME / "outbox" / str(day)
    folder.mkdir(parents=True, exist_ok=True)
    manifest = folder / "batch-1.json"
    if not manifest.exists():
        with connect("desktop_writer") as db:
            rows = db.execute(
                "SELECT pos,raw,outcome FROM co.deliveries WHERE topic='careops360.stays.v1' AND part=0 AND pos BETWEEN 0 AND 12 ORDER BY pos"
            ).fetchall()
        # Never upload unrecognized records, database credentials or identifiers from other sources.
        approved = Path("examples/H01_flow.jsonl").read_bytes().splitlines()
        events = []
        for i, ((pos, raw, outcome), sample) in enumerate(zip(rows, approved, strict=True)):
            if (
                i != pos
                or bytes(raw) != decode(sample).canonical().encode()
                or outcome not in ("applied", "duplicate")
            ):
                raise ValueError("unexpected event input")
            events.append(
                {
                    "topic": "careops360.stays.v1",
                    "partition": 0,
                    "offset": pos,
                    "raw": b64encode(bytes(raw)).decode(),
                    "outcome": outcome,
                }
            )
        feeds(folder, 2)
        # Preserve actual stay times. Only the simulated daily lab and finance feeds roll forward.
        clinical = (folder / "clinical.csv").read_text().splitlines()
        clinical = [
            line.replace("2026-04-06", str(day)) if line.startswith("lab,") else line
            for line in clinical
        ]
        finance = parse((folder / "finance.json").read_bytes())
        for row in finance:
            row["day"] = str(day)
            if row["kind"] in ("payment", "allocation"):
                row["paise"] = 76000 + day.weekday() * 1000
        feeds_in = {
            "csv": ("\n".join(clinical) + "\n").encode(),
            "json": encode(finance),
            "events": encode(events),
            "postgres": encode(
                [
                    {"position": i, "site": "H01", "patient": f"P{i}", "deleted": False}
                    for i in range(1, 11)
                ]
            ),
            "rest": encode(
                [
                    {
                        "site": "H01",
                        "id": str(i),
                        "item": "X",
                        "location": "A",
                        "qty": q,
                        "day": str(day),
                        "reorder": 3,
                    }
                    for i, q in enumerate([-2, 1])
                ]
            ),
        }
        expected = parse(Path("examples/release_controls.json").read_bytes())[1]["rows"]
        controls = {
            k: (
                v,
                expected[k],
                -1 if k == "events" else 0,
                12 if k == "events" else expected[k],
                100000 if k == "json" else 0,
            )
            for k, v in feeds_in.items()
        }
        manifest = stage(folder, 1, day, controls)
        store("sealed-" + str(day) + ".bin", sha(manifest.read_bytes()))
    if load("sealed-" + str(day) + ".bin") != sha(manifest.read_bytes()):
        raise ValueError("changed manifest")
    groups, bad = validate(verify(manifest))
    if bad:
        raise ValueError("invalid rows")
    return manifest, build(groups, day, fixture_config())["metrics"][0]


def configure(w, cfg):
    (origin,) = [j for j in w.jobs.list() if j.settings.name.startswith("CareOps360 H01 ")]
    (task,) = w.jobs.get(origin.job_id).settings.tasks
    parameters = task.notebook_task.base_parameters
    if parameters["schema"] != cfg["schema"]:
        raise ValueError("unexpected source schema")
    notebook = Path("databricks/05_desktop.py").read_bytes()
    path = "/Users/" + w.current_user.me().user_name + "/CareOps360_daily_" + sha(notebook)[:12]
    if cfg.get("notebook") != path:
        w.workspace.upload(
            path,
            io.BytesIO(notebook),
            format=workspace.ImportFormat.SOURCE,
            language=workspace.Language.PYTHON,
            overwrite=False,
        )
        cfg["notebook"] = path
        store("workspace.bin", cfg)
    task = jobs.Task(
        task_key="desktop_import",
        notebook_task=jobs.NotebookTask(
            notebook_path=path,
            base_parameters={"schema": cfg["schema"], "hashes": parameters["hashes"]},
        ),
        max_retries=1,
        min_retry_interval_millis=20000,
        timeout_seconds=600,
    )
    if "daily_job" not in cfg:
        cfg["daily_job"] = w.jobs.create(
            name="CareOps360 desktop daily",
            tasks=[task],
            max_concurrent_runs=1,
            timeout_seconds=1300,
        ).job_id
    else:
        w.jobs.update(job_id=cfg["daily_job"], new_settings=jobs.JobSettings(tasks=[task]))
    store("workspace.bin", cfg)


def transfer(w, cfg, day):
    manifest, local = snapshot(day)
    digest = sha(manifest.read_bytes())
    remote = f"/Volumes/workspace/{cfg['schema']}/landing/desktop/{day}/"
    for name in [e["path"] for e in parse(manifest.read_bytes())] + [manifest.name]:
        content = (manifest.parent / name).read_bytes()
        dest = remote + name
        try:
            stream = w.files.download(dest).contents
        except NotFound:
            w.files.create_directory(dest.rsplit("/", 1)[0])
            w.files.upload(dest, io.BytesIO(content), overwrite=False)
            stream = w.files.download(dest).contents
        with stream:
            if stream.read() != content:
                raise ValueError("Volume readback mismatch")
    print("Verified five payloads and manifest", day, flush=True)
    run = w.jobs.run_now(
        job_id=cfg["daily_job"], notebook_params={"business_day": str(day), "manifest_hash": digest}
    ).response.run_id
    print("Lakeflow submitted", flush=True)
    for _ in range(145):
        info = w.jobs.get_run(run)
        if info.state.result_state:
            break
        time.sleep(10)
    if info.state.result_state != jobs.RunResultState.SUCCESS:
        raise RuntimeError("Check the desktop_import task in Lakeflow")
    output = json.loads(w.jobs.get_run_output(info.tasks[-1].run_id).notebook_output.result)
    if output != {"digest": digest, "rows": 54, "metrics": local}:
        raise ValueError("cloud result differs from local controls")
    m = output["metrics"]
    reports = {
        "dashboard": m,
        "claims": {"rejection": m["rejection"]},
        "inventory": {"stock_out": m["stock_out"]},
        "revenue": {"collection": m["collection"]},
        "labs": {"median_hours": m["median_hours"], "p90_hours": m["p90_hours"]},
        "data-quality": {"batch": str(day), "source_rows": 54, "status": "released"},
    }
    with connect("desktop_writer") as db, db.transaction():
        for page, data in reports.items():
            db.execute(
                "INSERT INTO co.reports VALUES ('H01',%s,%s,%s,now()) ON CONFLICT DO NOTHING",
                (digest, page, Jsonb(data)),
            )
            if db.execute(
                "SELECT body FROM co.reports WHERE site='H01' AND release_id=%s AND section=%s",
                (digest, page),
            ).fetchone() != (data,):
                raise ValueError("local collision")
    store("checkpoint.bin", {"day": str(day), "digest": digest})
    print("Committed H01 reports", day, len(reports), flush=True)


def main():
    if "--setup" in sys.argv:
        w = client()
        configure(w, config(w))
        print("Job configured")
        return
    end = datetime.now(IST).date() - timedelta(days=1)
    if (HOME / "checkpoint.bin").is_file():
        start = date.fromisoformat(load("checkpoint.bin")["day"]) + timedelta(days=1)
    else:
        start = end
    if start > end:
        print("Already current", end)
        return
    stack()
    w = client()
    cfg = config(w)
    for offset in range(min(3, (end - start).days + 1)):
        transfer(w, cfg, start + timedelta(days=offset))


if __name__ == "__main__":
    logging.basicConfig(
        filename=HOME / "daily.log", level=logging.INFO, format="%(asctime)s %(message)s"
    )
    try:
        main()
    except Exception as exc:
        logging.getLogger(__name__).error("Daily failure %s", type(exc).__name__)
        raise
    logging.getLogger(__name__).info("Daily task completed")
