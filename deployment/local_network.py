"""Private Windows demo. No cloud credentials or hosted login reuse."""

import json
import os
import secrets
import sys
from datetime import date
from functools import lru_cache
from pathlib import Path

import httpx
import uvicorn
from psycopg.conninfo import make_conninfo

from deployment.bootstrap import connect
from deployment.client import HOME, load, store
from services import policy, sessions
from services.network import SITES, run

ROLES = {"staff": "operations", "patient": "policy_reader"}
ACCESS = "live-access.bin"
MODELS = {"CHAT": "qwen2.5:0.5b", "EMBED": "all-minilm:latest"}
HASHES = {
    "staff": "2f0229cef683c1d9bf027c869af6f559311d802b8631018572b0df3b217b293e",
    "patient": "d119a9a782af9b864e767f2e85e1bafe865bf3caef23bae64d30c9c03eb02e9c",
}


def configure():
    os.environ["CAREOPS_LOCAL_NETWORK"] = "1"
    for kind, digest in load("live-models.bin").items():
        os.environ["CAREOPS_" + kind] = MODELS[kind]
        os.environ["CAREOPS_" + kind + "_DIGEST"] = digest
        policy.model_id(kind)


def index():
    if not (HOME / "live-models.bin").exists():
        with httpx.Client(trust_env=False) as client:
            items = client.get("http://127.0.0.1:11434/api/tags").json()["models"]
        digests = {item["name"]: item["digest"] for item in items}
        store("live-models.bin", {k: digests[name] for k, name in MODELS.items()})
    configure()
    encoder = lru_cache(maxsize=32)(policy.embed)
    with connect("desktop_writer") as db, db.transaction():
        for label, role in ROLES.items():
            path = Path("examples/network") / (label + ".md")
            for site in SITES:
                meta = {
                    "site": site,
                    "role": role,
                    "document": policy.HANDBOOKS[role],
                    "version": "v1",
                    "approved": True,
                    "owner": "Synthetic training desk",
                    "start": "2025-01-01",
                    "end": "2030-01-01",
                    "sha256": HASHES[label],
                }
                policy.ingest(db, path, meta, date.today(), encoder=encoder)
    print("Handbooks indexed for", len(SITES), "hospitals")


def accounts():
    if not (HOME / ACCESS).exists():
        store(
            ACCESS,
            {label + "-" + site: secrets.token_urlsafe(15) for label in ROLES for site in SITES},
        )
    return load(ACCESS)


def serve():
    os.environ["CAREOPS_LOCAL_NETWORK"] = "1"
    if (HOME / "live-models.bin").exists():
        for kind, digest in load("live-models.bin").items():
            os.environ["CAREOPS_" + kind] = MODELS[kind]
            os.environ["CAREOPS_" + kind + "_DIGEST"] = digest
    os.environ.pop("CAREOPS_ACCOUNTS", None)
    os.environ["CAREOPS_USERS"] = json.dumps(
        {
            name: sessions.account(password, name[-3:], ROLES[name.split("-")[0]])
            for name, password in accounts().items()
        }
    )
    os.environ["CAREOPS_APP_DSN"] = make_conninfo(
        host="127.0.0.1",
        port=15432,
        dbname="careops",
        user="desktop_api",
        password=load("desktop_api.bin"),
    )
    uvicorn.run("services.api:app", host="127.0.0.1", port=8000, access_log=False)


if __name__ == "__main__":
    action = sys.argv[1]
    if action == "index":
        index()
    elif action == "serve":
        serve()
    elif action == "feed":
        with connect("desktop_writer") as db:
            run(db)
    elif action == "show" and sys.stdout.isatty():
        for user, password in accounts().items():
            print(user, password)
    elif action == "stack":
        from deployment.daily import stack

        stack()
    else:
        raise SystemExit("Use index, serve, feed, stack or show (private terminal only)")
