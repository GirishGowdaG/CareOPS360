"""Collect a synthetic shift CSV, equipment JSON, pharmacy REST and PostgreSQL inventory."""

import csv
import json
import socket
import time
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

import httpx
import uvicorn
from faker import Faker
from fastapi import FastAPI

from deployment.bootstrap import connect
from deployment.daily import IST, sha
from deployment.network import put
from services.network import SITES


def supplies(values):
    api = FastAPI()

    @api.get("/stock")
    def stock():
        return values

    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        server = uvicorn.Server(uvicorn.Config(api, log_level="error", access_log=False))
        thread = Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            for _ in range(100):
                if server.started:
                    break
                time.sleep(0.05)
            response = httpx.get(f"http://127.0.0.1:{sock.getsockname()[1]}/stock", trust_env=False)
            return response.raise_for_status().json()
        finally:
            server.should_exit = True
            thread.join(5)


def collect(w, c):
    day = datetime.now(IST).date()
    fake = Faker()
    fake.seed_instance(day.toordinal())
    with connect("desktop_writer") as db:
        beds = dict(db.execute("SELECT site,count(*) FROM co.staffed GROUP BY site"))
    with TemporaryDirectory() as temp:
        shifts = Path(temp) / "shifts.csv"
        equipment = Path(temp) / "equipment.json"
        with shifts.open("w", newline="") as f:
            csv.writer(f).writerows((s, fake.random_int(3, 8)) for s in SITES)
        equipment.write_text(json.dumps({s: fake.random_int(0, 3) for s in SITES}))
        with shifts.open() as f:
            roster = dict(csv.reader(f))
        due = json.loads(equipment.read_bytes())
        stock = supplies({s: fake.random_int(0, 60) for s in SITES})
        if any(sorted(source) != list(SITES) for source in (roster, due, stock, beds)):
            raise ValueError("Missing source sites")
        data = [
            {
                "site": s,
                "staffed": beds[s],
                "on_shift": int(roster[s]),
                "due": due[s],
                "stock": stock[s],
                "as_of": day.isoformat(),
            }
            for s in SITES
        ]
    payload = json.dumps(data, sort_keys=True).encode()
    key = sha(payload)
    put(w, f"/Volumes/workspace/{c['schema']}/landing/ward_inputs/{key}.json", payload)
    return key
