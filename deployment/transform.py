"""Use the existing renewable Windows session for a short-lived dbt child."""

import os
import subprocess
from pathlib import Path
from urllib.parse import urlparse

from deployment.client import HOME, client, load


def build(w, c):
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    env.update(
        CAREOPS_HOST=urlparse(w.config.host).hostname,
        CAREOPS_SCHEMA=c["schema"],
        CAREOPS_HTTP="/sql/1.0/warehouses/" + c["warehouse"],
        DBT_ENV_SECRET_WARD=w.config.authenticate()["Authorization"].removeprefix("Bearer "),
        DBT_SEND_ANONYMOUS_USAGE_STATS="false",
        DBT_USE_COLORS="false",
        DBT_LOG_PATH=str(HOME / "dbt-logs"),
        DBT_TARGET_PATH=str(HOME / "dbt-output"),
        PYTHONUTF8="1",
    )
    exe = HOME / "dbt" / "Scripts" / "dbt.exe"
    subprocess.run(
        [str(exe), "build", "--profiles-dir", ".", "--no-partial-parse"],
        cwd=Path("analytics"),
        env=env,
        check=True,
        timeout=700,
    )


if __name__ == "__main__":
    build(client(), load("workspace.bin"))
