"""Publish only the checked aggregate snapshot and a fixed list of app assets."""

import io
import json
import logging
import sys
from datetime import date, timedelta
from pathlib import Path

from databricks.sdk.service import apps, workspace

from deployment.bootstrap import connect
from deployment.client import HOME, client, load, store
from deployment.daily import sha
from pipeline.extract import encode
from pipeline.insights import insights
from pipeline.network import SITES, calculate, generate, verify_scores

NAME = "careops360-network"
FILES = (
    "app.yaml",
    "requirements.txt",
    "server.py",
    "index.html",
    "app.css",
    "assistant.py",
    "guide.json",
)


def snapshot(cp):
    day = date.fromisoformat(cp["day"])
    feeds = {s: generate(s, day) for s in SITES}
    if sha(encode(feeds)) != cp["digest"]:
        raise ValueError("unexpected network checkpoint")
    metrics = calculate(feeds, day)
    with connect("desktop_api") as db:
        rows = db.execute(
            """SELECT site,section,body FROM co.reports WHERE release_id=%s
            AND section IN ('dashboard','forecasts/admissions') ORDER BY site,section""",
            (cp["digest"],),
        ).fetchall()
    sections = {(s, k): v for s, k, v in rows}
    if len(sections) != 20 or any(sections[s, "dashboard"] != metrics[s] for s in SITES):
        raise ValueError("unverified reports")
    scores = [r for s in SITES for r in sections[s, "forecasts/admissions"]]
    verify_scores(scores, day)
    hospitals = []
    for site in SITES:
        points = sorted((r for r in scores if r["site"] == site), key=lambda r: r["horizon"])
        hospitals.append(
            {
                **metrics[site],
                **insights(site, day, feeds[site], metrics[site]),
                "scores": [
                    {
                        "day": r["day"],
                        "forecast": float(r["forecast"]),
                        "baseline": int(r["baseline"]),
                    }
                    for r in points
                ],
            }
        )
    return json.dumps({"day": str(day), "hospitals": hospitals}, allow_nan=False).encode()


def publish(bundle, supplement=None):
    cp = load("network-checkpoint.bin")
    cfg = load("online.bin")
    assets = {f: (Path("hosted") / f).read_bytes() for f in FILES}
    assets["app.js"] = bundle.read_bytes()
    assets["roles.json"] = encode(load("demo-logins.bin")["verifiers"])
    grants = load("chat-access.bin") if (HOME / "chat-access.bin").is_file() else {}
    for email, grant in grants.items():
        if (
            email != email.casefold()
            or "@" not in email
            or set(grant) != {"role", "site"}
            or grant["role"] not in {"patient", "staff"}
            or grant["site"] not in SITES
        ):
            raise ValueError("Invalid private chat access mapping")
    assets["chat-access.json"] = encode(grants)
    named = load("dashboard-access.bin") if (HOME / "dashboard-access.bin").exists() else {}
    for email, entry in named.items():
        if (
            email != email.casefold()
            or "@" not in email
            or set(entry) != {"role", "site"}
            or entry["role"] not in {"staff", "patient"}
            or entry["site"] not in SITES
        ):
            raise ValueError("Invalid named access")
    assets["dashboard-access.json"] = encode(named)
    if supplement is not None:
        if set(supplement) != {"wards", "planning"} or any(
            sorted(rows) != list(SITES) for rows in supplement.values()
        ):
            raise ValueError("Incomplete Gold release")
        assets["release.json"] = encode({**json.loads(snapshot(cp)), **supplement})
    fingerprint = sha(encode({k: sha(v) for k, v in assets.items()}))
    if cfg.get("digest") == cp["digest"] and cfg.get("build") == fingerprint:
        logging.getLogger("daily").info("Online release already published %s", cp["day"])
        return
    if supplement is None:
        assets["release.json"] = snapshot(cp)
    w = client()
    app = w.apps.get(NAME)
    if not app.id or cfg["id"] != app.id:
        raise ValueError("unexpected app")
    owner = w.current_user.me().user_name
    if not owner or "@" not in owner or "/" in owner:
        raise ValueError("owner email required")
    assets["owner.txt"] = owner.encode()
    folder = f"/Users/{owner}/CareOps360_dashboard/{cp['day']}-{fingerprint[:12]}"
    w.workspace.mkdirs(folder)
    for filename, body in assets.items():
        w.workspace.upload(
            folder + "/" + filename,
            io.BytesIO(body),
            format=workspace.ImportFormat.RAW,
            overwrite=True,
        )
    print(
        "Validated 10 hospitals, 70 predictions. App compute",
        app.compute_status.state.value,
        flush=True,
    )
    if app.compute_status.state.value == "STOPPED":
        w.apps.start(NAME).result(timeout=timedelta(minutes=12))
    release = w.apps.deploy(
        NAME,
        apps.AppDeployment(
            source_code_path="/Workspace" + folder, mode=apps.AppDeploymentMode.SNAPSHOT
        ),
    ).result(timeout=timedelta(minutes=12))
    if release.status.state.value != "SUCCEEDED":
        raise RuntimeError("app deployment failed")
    cfg.update(
        digest=cp["digest"], day=cp["day"], build=fingerprint, deployment=release.deployment_id
    )
    store("online.bin", cfg)
    logging.getLogger("daily").info("Published online release %s", cp["day"])
    print("Published", cp["day"], app.url)


def setup():
    if (HOME / "online.bin").exists():
        raise ValueError("App already configured")
    w = client()
    app = w.apps.create(
        apps.App(
            name=NAME,
            description="CareOps360 private synthetic daily network and seven-day forecasts",
        ),
        no_compute=True,
    ).response
    store("online.bin", {"name": NAME, "id": app.id})


if __name__ == "__main__":
    if "--setup" in sys.argv:
        setup()
    else:
        publish(Path(sys.argv[1]))
