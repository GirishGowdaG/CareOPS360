"""Desktop to Lakeflow and back for ten synthetic hospitals."""

import io
import json
import sys
import time
from datetime import date, datetime, timedelta
from itertools import islice
from pathlib import Path
from zipfile import ZipFile, ZipInfo

from databricks.sdk.errors import NotFound
from databricks.sdk.service import jobs, workspace
from psycopg.types.json import Jsonb

from deployment.bootstrap import connect
from deployment.client import HOME, client, load, store
from deployment.daily import IST, sha, stack
from deployment.dashboard import config
from pipeline.extract import encode
from pipeline.network import SITES, calculate, generate, verify_scores


def put(w, dest, content):
    try:
        stream = w.files.download(dest).contents
    except NotFound:
        w.files.create_directory(dest.rsplit("/", 1)[0])
        w.files.upload(dest, io.BytesIO(content), overwrite=False)
        stream = w.files.download(dest).contents
    with stream:
        if stream.read() != content:
            raise ValueError("Volume readback mismatch")


def landing(cfg):
    return f"/Volumes/workspace/{cfg['schema']}/landing/network/v1/"


def package_core():
    buf = io.BytesIO()
    with ZipFile(buf, "w") as package:
        for folder, files in [
            ("pipeline", "__init__ release warehouse extract network network_model lake"),
            ("src/careops360", "__init__ batch ward contracts/__init__ contracts/admission"),
        ]:
            for stem in files.split():
                path = f"{folder}/{stem}.py"
                package.writestr(ZipInfo(path.removeprefix("src/")), Path(path).read_bytes())
    return buf.getvalue()


def configure(w, cfg):
    if cfg.get("lake_active"):
        raise RuntimeError("Use deployment.lakeflow for the managed network job")
    core = package_core()
    put(w, landing(cfg) + sha(core) + ".zip", core)
    notebook = Path("databricks/06_network.py").read_bytes()
    path = "/Users/" + w.current_user.me().user_name + "/CareOps360_network_" + sha(notebook)[:12]
    if cfg.get("network_notebook") != path:
        w.workspace.upload(
            path,
            io.BytesIO(notebook),
            format=workspace.ImportFormat.SOURCE,
            language=workspace.Language.PYTHON,
            overwrite=False,
        )
        cfg["network_notebook"] = path
        store("workspace.bin", cfg)
    task = jobs.Task(
        task_key="network_import",
        notebook_task=jobs.NotebookTask(
            notebook_path=path,
            base_parameters={"schema": cfg["schema"], "core_hash": sha(core)},
        ),
        max_retries=1,
        min_retry_interval_millis=20000,
        timeout_seconds=600,
    )
    if "network_job" not in cfg:
        cfg["network_job"] = w.jobs.create(
            name="CareOps360 network daily",
            tasks=[task],
            max_concurrent_runs=1,
            timeout_seconds=1300,
        ).job_id
    else:
        w.jobs.update(job_id=cfg["network_job"], new_settings=jobs.JobSettings(tasks=[task]))
    store("workspace.bin", cfg)


def reports(day, m, scores):
    return {
        "forecasts/admissions": scores,
        "dashboard": m,
        "claims": {"rejection": m["rejection"]},
        "inventory": {"stock_out": m["stock_out"]},
        "revenue": {"collection": m["collection"]},
        "labs": {"median_hours": m["median_hours"], "p90_hours": m["p90_hours"]},
        "data-quality": {"batch": str(day), "source_rows": m["source_rows"], "status": "released"},
    }


def cloud_result(w, cfg, day, digest):
    # Reuse the cloud release after a scheduled run, even when Windows was offline.
    if cfg.get("lake_active"):
        for run in islice(w.jobs.list_runs(job_id=cfg["network_job"], expand_tasks=True), 8):
            if run.state.result_state != jobs.RunResultState.SUCCESS:
                continue
            task = run.tasks[0]
            if task.notebook_task.notebook_path != cfg["network_notebook"]:
                continue
            result = json.loads(w.jobs.get_run_output(task.run_id).notebook_output.result)
            if result["digest"] == digest:
                return result
    run = w.jobs.run_now(
        job_id=cfg["network_job"],
        notebook_params={"business_day": str(day), "manifest_hash": digest},
    ).response.run_id
    print("Lakeflow submitted", flush=True)
    for _ in range(170):
        info = w.jobs.get_run(run)
        if info.state.result_state:
            break
        time.sleep(10)
    if info.state.result_state != jobs.RunResultState.SUCCESS:
        raise RuntimeError("Check the network_import task in Lakeflow")
    return json.loads(w.jobs.get_run_output(info.tasks[-1].run_id).notebook_output.result)


def transfer(w, cfg, day):
    data = {s: generate(s, day) for s in SITES}
    local = calculate(data, day)
    payload = encode(data)
    digest = sha(payload)
    put(w, landing(cfg) + str(day) + ".json", payload)
    print("Verified network inputs", day, flush=True)
    output = cloud_result(w, cfg, day, digest)
    if output["digest"] != digest or output["metrics"] != local:
        raise ValueError("network controls failed")
    scores = output["scores"]
    verify_scores(scores, day)
    with connect("desktop_writer") as db, db.transaction():
        for site, m in local.items():
            pages = reports(day, m, [s for s in scores if s["site"] == site])
            for section, body in pages.items():
                key = (site, digest, section)
                db.execute(
                    "INSERT INTO co.reports VALUES (%s,%s,%s,%s,now()) ON CONFLICT DO NOTHING",
                    (*key, Jsonb(body)),
                )
                if db.execute(
                    "SELECT body FROM co.reports WHERE site=%s AND release_id=%s AND section=%s",
                    key,
                ).fetchone() != (body,):
                    raise ValueError("local report mismatch")
    store("network-checkpoint.bin", {"day": str(day), "digest": digest})
    print("Verified ten hospitals and 70 forecasts", day, flush=True)


def main():
    if "--setup" in sys.argv:
        w = client()
        configure(w, config(w))
        print("Job configured")
        return
    end = datetime.now(IST).date() - timedelta(days=1)
    if (HOME / "network-checkpoint.bin").is_file():
        start = date.fromisoformat(load("network-checkpoint.bin")["day"]) + timedelta(days=1)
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
    main()
