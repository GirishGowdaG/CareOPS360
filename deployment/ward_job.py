"""Run the private Auto Loader task and check its committed delivery cursor."""

import io
import time
from pathlib import Path

from databricks.sdk.service import jobs, workspace

from deployment.client import HOME, client, load, store
from deployment.daily import sha
from deployment.ward_sources import collect


def ingest(w, c, forecast=False):
    inputs = "" if forecast else collect(w, c)
    state = "ward-ml.bin" if forecast else "ward-job.bin"
    name = "CareOps360 ward model" if forecast else "CareOps360 PostgreSQL ward"
    data = Path(
        "databricks/10_ward_forecast.py" if forecast else "databricks/09_ward.py"
    ).read_bytes()
    path = f"/Users/{w.current_user.me().user_name}/CareOps360/releases/ward_{sha(data)[:16]}"
    w.workspace.upload(
        path,
        io.BytesIO(data),
        format=workspace.ImportFormat.SOURCE,
        language=workspace.Language.PYTHON,
        overwrite=True,
    )
    task = jobs.Task(
        task_key="ward",
        notebook_task=jobs.NotebookTask(
            notebook_path=path, base_parameters={"schema": c["schema"], "inputs": inputs}
        ),
        timeout_seconds=900,
    )
    if not (HOME / state).exists():
        store(state, w.jobs.create(name=name, tasks=[task], max_concurrent_runs=1).job_id)
    jid = load(state)
    if w.jobs.get(jid).settings.name != name:
        raise ValueError("Unexpected job")
    w.jobs.update(job_id=jid, new_settings=jobs.JobSettings(tasks=[task]))
    rid = w.jobs.run_now(job_id=jid).response.run_id
    print("Ward run", rid, flush=True)
    for _ in range(130):
        r = w.jobs.get_run(rid)
        if r.state.result_state:
            out = w.jobs.get_run_output(r.tasks[0].run_id)
            if r.state.result_state != jobs.RunResultState.SUCCESS:
                raise RuntimeError((out.error or "Job failed")[:500].replace(c["schema"], "schema"))
            print(out.notebook_output.result, flush=True)
            return
        time.sleep(8)
    raise TimeoutError("Auto Loader")


if __name__ == "__main__":
    ingest(client(), load("workspace.bin"))
