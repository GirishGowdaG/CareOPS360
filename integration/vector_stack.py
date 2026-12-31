"""Exercise actual pgvector storage with deterministic stand-ins for Ollama."""

import hashlib
import json
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

from services import policy


def exercise_vector(db):
    path = Path("examples/H01_capacity_guide.md")
    today = date.today()
    meta = {
        "site": "H01",
        "role": "operations",
        "document": policy.GUIDE,
        "version": "v1.0",
        "owner": "demo",
        "start": (today - timedelta(days=2)).isoformat(),
        "end": (today + timedelta(days=2)).isoformat(),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "approved": True,
    }

    def query(site="H01", role="operations"):
        return policy.answer(db, site, role, "Who reviews capacity?")

    def echo(path, body):
        return {"response": json.dumps({"quote": json.loads(body["prompt"])["evidence"]})}

    with (
        patch.object(policy, "embed", return_value=("fixture:2", "[1,0]")) as embed,
        patch.object(policy, "model_id", return_value=("echo", "fixture")),
        patch.object(policy, "local", side_effect=echo),
    ):
        draft = dict(meta, approved=False)
        assert policy.ingest(db, path, draft, today) == 0
        assert policy.ingest(db, path, dict(meta, end=today.isoformat()), today) == 0
        embed.assert_not_called()
        assert policy.ingest(db, path, meta, today) == 1
        assert policy.ingest(db, path, meta, today) == 0
        assert query().endswith("[Capacity review guide v1.0, section 2]")
        assert query("H02") == query(role="finance") == policy.MISSING
        embed.return_value = ("fixture:3", "[1,0,0]")
        assert query() == policy.MISSING
        embed.return_value = ("fixture:2", "[1,0]")
        assert policy.ingest(db, path, draft, today) == 0
        assert query() == policy.MISSING
        assert db.execute("SELECT count(*) FROM co.policies").fetchone() == (1,)
        print("PASS scoped pgvector search, reindex, draft, expiry, model mismatch and withdrawal")
