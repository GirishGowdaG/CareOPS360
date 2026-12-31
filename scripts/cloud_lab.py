"""Submit one private, finite serverless lab with the caller's authenticated SDK client."""

import hashlib
import io
import json
import os
import re
import uuid
from pathlib import Path

from databricks.sdk.errors import DatabricksError
from databricks.sdk.service import catalog, jobs, workspace

state = {}


def run(w, me, folder=None):
    try:
        if "run_id" in state:
            info = w.jobs.get_run(state["run_id"])
            print("Lakeflow", info.state.life_cycle_state, info.state.result_state)
            for task in info.tasks:
                print(
                    task.task_key,
                    task.state.life_cycle_state,
                    task.state.result_state,
                    "attempt",
                    task.attempt_number,
                )
                if task.state.result_state:
                    output = w.jobs.get_run_output(task.run_id)
                    if output.error:
                        message = output.error.replace(me.user_name, "[user]").replace(
                            state["schema"], "[schema]"
                        )
                        print(re.sub(r"https?://[^ ]+", "[url]", message)[:280])
                    elif output.notebook_output:
                        print(output.notebook_output.result[:480])
            if info.state.result_state and info.state.result_state != jobs.RunResultState.SUCCESS:
                del state["run_id"]
            return
        root = Path(folder or os.environ.get("CAREOPS_STAGE", Path("checks/private/h01")))
        names = ["core.zip", "settings.json", "controls.json", "batch-1.json", "batch-2.json"]
        hashes = {n: hashlib.sha256((root / n).read_bytes()).hexdigest() for n in names}
        schema = state.setdefault("schema", "careops_run_" + uuid.uuid4().hex[:12])
        volume = f"/Volumes/workspace/{schema}/landing"
        if "schema_created" not in state:
            w.schemas.create(name=schema, catalog_name="workspace")
            state["schema_created"] = True
        if "volume" not in state:
            w.volumes.create(
                catalog_name="workspace",
                schema_name=schema,
                name="landing",
                volume_type=catalog.VolumeType.MANAGED,
            )
            state["volume"] = True
        paths = [p.relative_to(root).as_posix() for p in root.rglob("payload")]
        if len(paths) != 10:
            raise ValueError("Expected ten source payloads")
        for name in [*sorted(paths), *names]:
            if name in state:
                continue
            data = (root / name).read_bytes()
            dest = volume + "/" + name
            if "/" in name:
                w.files.create_directory(dest.rsplit("/", 1)[0])
            w.files.upload(dest, io.BytesIO(data), overwrite=False)
            state[name] = True
            with w.files.download(dest).contents as stream:
                if stream.read() != data:
                    raise ValueError("readback mismatch")
        print("Verified 10 files, 3 dependencies and 2 completed manifests")
        local = Path("databricks/04_release.py").read_bytes()
        path = "/Users/" + me.user_name + "/" + schema + "_" + hashlib.sha256(local).hexdigest()[:8]
        if path not in state:
            w.workspace.upload(
                path,
                io.BytesIO(local),
                format=workspace.ImportFormat.SOURCE,
                language=workspace.Language.PYTHON,
                overwrite=False,
            )
            state[path] = True
        task = jobs.Task(
            task_key="release",
            notebook_task=jobs.NotebookTask(
                notebook_path=path,
                base_parameters={
                    "schema": schema,
                    "hashes": json.dumps(hashes),
                    "interrupt": "once",
                },
            ),
            max_retries=1,
            min_retry_interval_millis=10000,
            timeout_seconds=600,
        )
        if "job" not in state:
            state["job"] = w.jobs.create(
                name="CareOps360 H01 " + schema[-6:],
                tasks=[task],
                max_concurrent_runs=1,
                timeout_seconds=1350,
            ).job_id
        else:
            w.jobs.update(job_id=state["job"], new_settings=jobs.JobSettings(tasks=[task]))
        state["run_id"] = w.jobs.run_now(job_id=state["job"]).response.run_id
        print("Lakeflow submitted")
    except (DatabricksError, OSError, ValueError, TypeError, AttributeError) as exc:
        print("Lab stage", len(state), type(exc).__name__, getattr(exc, "error_code", None))
        print(
            re.sub(
                r"https?://[^ ]+", "[url]", str(exc).replace(me.user_name, "[user]").splitlines()[0]
            )[:200]
        )
