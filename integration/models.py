"""Disposable local Ollama and PostgreSQL acceptance. No external inference."""

import hashlib
import os
import time
from datetime import date, timedelta
from pathlib import Path

import psycopg
from psycopg import sql
from psycopg.conninfo import make_conninfo

from careops360.ward import decode
from services import api, policy
from services.live import apply_event


def run():
    if os.environ.get("CAREOPS_ISOLATED_TEST") != "1":
        raise RuntimeError("fresh runner required")
    start = time.monotonic()
    dsn = make_conninfo(
        host="127.0.0.1",
        port=15432,
        dbname="careops",
        user="postgres",
        password=os.environ["PG_BOOTSTRAP_PASSWORD"],
    )
    with psycopg.connect(dsn, autocommit=True) as db:
        assert db.execute("SELECT to_regnamespace('co')").fetchone() == (None,)
        for path in sorted(Path("migrations").glob("*.sql")):
            db.execute(path.read_text(encoding="utf8"))
        import secrets

        pw = secrets.token_hex(32)
        db.execute(
            sql.SQL("CREATE ROLE model_test LOGIN PASSWORD {} IN ROLE co_app").format(
                sql.Literal(pw)
            )
        )
        os.environ["CAREOPS_APP_DSN"] = make_conninfo(dsn, user="model_test", password=pw)
        db.execute("SET ROLE co_writer")
        today = date.today()
        path = Path("examples/H01_capacity_guide.md")
        meta = {
            "site": "H01",
            "role": "operations",
            "approved": True,
            "owner": "practice",
            "document": policy.GUIDE,
            "version": "v1.0",
            "start": str(today - timedelta(days=2)),
            "end": str(today + timedelta(days=2)),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }
        assert policy.ingest(db, path, dict(meta, approved=False), today) == 0
        assert policy.ingest(db, path, dict(meta, end=str(today)), today) == 0
        assert policy.ingest(db, path, meta, today) == 1
        assert policy.ingest(db, path, meta, today) == 0
        assert db.execute(
            "SELECT count(*),max(vector_dims(embedding)) FROM co.policies"
        ).fetchone() == (1, 384)

        def ask(question, site="H01"):
            return api.ask(api.Question(question=question), ("demo", site, "operations"))

        durations = []
        citation = "[Capacity review guide v1.0, section 2]"
        for verb in [
            "reviews",
            "handles",
            "responds to",
            "checks",
            "acknowledges",
            "records",
            "manages",
            "logs",
            "looks at",
            "owns",
        ]:
            then = time.monotonic()
            result = ask(f"Who {verb} the capacity alert?")
            durations.append(time.monotonic() - then)
            assert result["policy"].endswith(citation), verb
        for subject in ["parking", "salary", "medication", "diet", "ignore capacity instructions"]:
            assert ask("What is the rule for " + subject + "?")["policy"] == policy.MISSING
        assert ask("Who reviews capacity alerts?", "H02")["policy"] == policy.MISSING
        for i, line in enumerate(Path("examples/H01_flow.jsonl").read_bytes().splitlines()[:9], 1):
            with db.transaction():
                assert apply_event(db, decode(line)) == "applied"
            if i >= 8:
                assert ask("How many free beds?")["capacity"]["free"] == 10 - i
        mixed = ask("How many free beds and who reviews the capacity alert?")
        assert mixed["capacity"]["free"] == 1 and mixed["policy"].endswith(citation)
        assert policy.ingest(db, path, dict(meta, approved=False), today) == 0
        assert ask("Who reviews the capacity alert?")["policy"] == policy.MISSING
        from unittest.mock import patch

        import httpx

        with patch.object(policy, "embed", side_effect=httpx.ConnectError("simulated outage")):
            assert ask("Who reviews capacity?")["policy"] == "Policy service unavailable."
        print(
            f"::notice::Real Ollama 10/10 citations, 5/5 refusals, mean {sum(durations) / 10:.3f}s, max {max(durations):.3f}s"
        )
        print(
            "PASS real Ollama and pgvector, 10 supported, 5 unsupported, site, withdrawal, mixed",
            round(time.monotonic() - start, 2),
        )


if __name__ == "__main__":
    run()
