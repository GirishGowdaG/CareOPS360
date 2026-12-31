"""Stage a content-addressed release and promote only after a successful Lakeflow trial."""

import io
import json
import re
import sys
from datetime import date
from pathlib import Path

from databricks.sdk.errors import NotFound
from databricks.sdk.service import jobs, workspace

from deployment.client import HOME, client, load, store
from deployment.daily import sha
from deployment.network import landing, package_core, put
from deployment.verify_lake import verify


def operations(w, base, schema):
    if not re.fullmatch(r"careops_run_[a-f0-9]{12}", schema):
        raise ValueError("Unexpected schema")
    source = (
        Path("databricks/08_operations.py").read_bytes().replace(b"CAREOPS_SCHEMA", schema.encode())
    )
    path = base + "/Start here - network operations"
    try:
        w.workspace.get_status(path)
    except NotFound:
        w.workspace.upload(
            path,
            io.BytesIO(source),
            format=workspace.ImportFormat.SOURCE,
            language=workspace.Language.PYTHON,
            overwrite=False,
        )
    else:
        with w.workspace.download(path, format=workspace.ExportFormat.SOURCE) as existing:
            if (
                existing.read().replace(b"\r\n", b"\n").strip()
                != source.replace(b"\r\n", b"\n").strip()
            ):
                raise ValueError("Review existing index before updating")
    if not w.workspace.get_status(path).object_id:
        raise ValueError("Workspace index missing")


def main():
    w = client()
    c = load("workspace.bin")
    cp = load("network-checkpoint.bin")
    owner = w.current_user.me().user_name
    base = f"/Users/{owner}/CareOps360"
    if "--index" in sys.argv:
        operations(w, base, c["schema"])
        print("Workspace index verified")
        return
    job = w.jobs.get(c["network_job"])
    if job.settings.name != "CareOps360 network daily" or len(job.settings.tasks) != 1:
        raise ValueError("Unexpected target")
    notebook = Path("databricks/07_lakehouse.py").read_bytes()
    pkg = package_core()
    fingerprint = sha(notebook + pkg)
    path = base + "/releases/network_" + fingerprint[:16]
    params = {
        "schema": c["schema"],
        "core_hash": sha(pkg),
        "business_day": "auto",
        "manifest_hash": "auto",
        "experiment": base + "/Admissions daily",
        "install_views": "no",
    }
    if "--trial" in sys.argv:
        w.workspace.mkdirs(base + "/releases")
        put(w, landing(c) + sha(pkg) + ".zip", pkg)
        w.workspace.upload(
            path,
            io.BytesIO(notebook),
            format=workspace.ImportFormat.SOURCE,
            language=workspace.Language.PYTHON,
            overwrite=True,
        )
        trial = dict(
            params, business_day=cp["day"], manifest_hash=cp["digest"], install_views="yes"
        )
        task = jobs.Task(
            task_key="network_import",
            notebook_task=jobs.NotebookTask(notebook_path=path, base_parameters=trial),
            timeout_seconds=1600,
        )
        if "validation_job" not in c:
            c["validation_job"] = w.jobs.create(
                name="CareOps360 lakehouse validation",
                tasks=[task],
                max_concurrent_runs=1,
                timeout_seconds=1800,
            ).job_id
            store("workspace.bin", c)
        else:
            w.jobs.update(job_id=c["validation_job"], new_settings=jobs.JobSettings(tasks=[task]))
        rid = w.jobs.run_now(job_id=c["validation_job"]).response.run_id
        store("lake-trial.bin", {"run": rid, "build": fingerprint})
        print("Submitted", rid)
        return
    trial = load("lake-trial.bin")
    run = w.jobs.get_run(trial["run"])
    print(run.state.life_cycle_state, run.state.result_state)
    if run.state.result_state != jobs.RunResultState.SUCCESS:
        if run.state.result_state:
            out = w.jobs.get_run_output(run.tasks[0].run_id)
            print((out.error or "")[:800].replace(owner, "[owner]"))
        if "--promote" in sys.argv:
            raise RuntimeError("Successful trial required before promotion")
        return
    out = json.loads(w.jobs.get_run_output(run.tasks[0].run_id).notebook_output.result)
    if trial["build"] != fingerprint or out["digest"] != cp["digest"] or len(out["scores"]) != 70:
        raise ValueError("Revalidate the current build")
    print("Verified model version", out["version"])
    if "--promote" not in sys.argv:
        return
    version = w.model_versions.get(
        full_name="workspace." + c["schema"] + ".admissions_forest", version=int(out["version"])
    )
    if version.status.value != "READY" or version.run_id != out["run_id"]:
        raise ValueError("Model lineage mismatch")
    verify(w, c, date.fromisoformat(cp["day"]))
    if not (HOME / "pre-lake.bin").exists():
        store("pre-lake.bin", job.settings.as_dict())
    task = jobs.Task(
        task_key="network_import",
        notebook_task=jobs.NotebookTask(notebook_path=path, base_parameters=params),
        timeout_seconds=780,
        max_retries=1,
        min_retry_interval_millis=30000,
    )
    schedule = jobs.CronSchedule(
        quartz_cron_expression="0 30 0 * * ?",
        timezone_id="Asia/Kolkata",
        pause_status=jobs.PauseStatus.UNPAUSED,
    )
    settings = jobs.JobSettings(
        tasks=[task],
        schedule=schedule,
        timeout_seconds=1650,
        max_concurrent_runs=1,
        email_notifications=jobs.JobEmailNotifications(on_failure=[owner]),
    )
    w.jobs.update(job_id=c["network_job"], new_settings=settings)
    saved = w.jobs.get(c["network_job"]).settings
    if (
        saved.schedule != schedule
        or saved.email_notifications.on_failure != [owner]
        or saved.tasks[0].notebook_task.notebook_path != path
    ):
        raise ValueError("Review saved job settings")
    c.update(lake_active=True, network_notebook=path)
    store("workspace.bin", c)
    print("Daily cloud schedule and failure recipient verified")


if __name__ == "__main__":
    main()
