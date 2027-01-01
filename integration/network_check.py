"""Opt-in local acceptance test. Uses private demo logins without displaying them."""

import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from threading import Event

import httpx

from deployment.bootstrap import connect
from deployment.local_network import accounts
from services.network import SITES, run

ORIGIN = "http://127.0.0.1:3000"


def check(site, role, secret, chat, ready):
    arrivals = {}
    other = "H01" if site != "H01" else "H02"
    with httpx.Client(
        base_url=ORIGIN + "/v1/", headers={"Origin": ORIGIN}, trust_env=False, timeout=110
    ) as api:
        profile = (
            api.post("session", json={"username": role + "-" + site, "password": secret})
            .raise_for_status()
            .json()
        )
        assert profile["site"] == site
        api.headers["X-CSRF-Token"] = profile["csrf"]
        assert api.get(f"hospitals/{other}/capacity").status_code == 403
        assert (
            api.post("assistant/ask", json={"question": f"How many beds in {other}?"}).status_code
            == 403
        )
        response = api.get(f"hospitals/{site}/capacity")
        if role == "patient":
            assert response.status_code == 403
            assert api.get("alerts").status_code == 403
            assert (
                api.post("assistant/ask", json={"question": "How many beds are free?"}).status_code
                == 403
            )
            question = "Where can I collect my lab reports?"
            expected = "Patient handbook"
        else:
            row = response.raise_for_status().json()
            assert row["site"] == site and row["staffed"] == row["occupied"] + row["free"] == 10
            api.get("alerts").raise_for_status()
            current = (
                api.post("assistant/ask", json={"question": "How many beds are free?"})
                .raise_for_status()
                .json()
            )
            assert current["capacity"]["site"] == site
            question = "Who reviews capacity alerts?"
            expected = "Operations handbook"
            if not chat:
                with api.stream(
                    "GET", "live/events", headers={"Last-Event-ID": str(row["seq"])}
                ) as stream:
                    stream.raise_for_status()
                    ready.set()
                    for line in stream.iter_lines():
                        if line.startswith("id: "):
                            seq = int(line[4:])
                        if line.startswith("data: "):
                            data = json.loads(line[6:])
                            assert data["site"] == site and data["free"] + data["occupied"] == 10
                            arrivals[seq] = time.time()
                            if len(arrivals) == 10:
                                break
                    else:
                        raise RuntimeError("Missing census")
        if chat:
            result = (
                api.post("assistant/ask", json={"question": question})
                .raise_for_status()
                .json()["policy"]
            )
            print(site, role, result, flush=True)
            assert expected in result
        api.delete("session").raise_for_status()
        return arrivals


def main(chat):
    secrets = accounts()
    with ExitStack() as stack:
        pool = stack.enter_context(ThreadPoolExecutor(max_workers=1 if chat else 10))
        ready = {s: Event() for s in SITES}
        futures = [
            pool.submit(check, s, r, secrets[r + "-" + s], chat, ready[s])
            for r in ("patient", "staff")
            for s in SITES
        ]
        if not chat:
            for f in futures[:10]:
                f.result()
            for flag, f in zip(ready.values(), futures[10:], strict=True):
                if not flag.wait(20):
                    f.result(timeout=1)
                    raise TimeoutError("No stream")
            with connect("desktop_writer") as db:
                run(db, 10, 0.5)
                arrivals = {seq: t for f in futures for seq, t in f.result().items()}
                assert len(arrivals) == 100
                occurred = db.execute(
                    "SELECT seq,occurred FROM co.changes WHERE seq=ANY(%s)", (list(arrivals),)
                ).fetchall()
                lags = sorted(arrivals[seq] - when.timestamp() for seq, when in occurred)
                print(
                    "100 events, producer to Next.js stream, p95 and maximum seconds",
                    lags[94],
                    lags[-1],
                )
                assert lags[94] <= 5
        for f in futures:
            f.result()
        print("Passed 20 accounts")


if __name__ == "__main__":
    main("--chat" in sys.argv)
