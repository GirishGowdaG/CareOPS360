"""Daily controls, delivered independently of live capacity alerts."""

import time
from datetime import date, timedelta
from unittest.mock import patch

import httpx

from services.live import deliver
from services.rules import observe


def exercise_daily(db):
    start = date(2026, 4, 6)
    for kind, value, limit in (
        ("low stock", 4, 5),
        ("late lab", 3601, 3600),
        ("payment mismatch", 1, 0),
    ):

        def sample(offset, reading, kind=kind, limit=limit):
            return observe(db, "H01", kind, "test", start + timedelta(days=offset), reading, limit)

        assert sample(0, limit) is None
        first = sample(1, value)
        assert first and sample(1, value) == sample(2, value) == first
        if kind == "low stock":
            with patch("services.live.SMTP", side_effect=ConnectionRefusedError):
                assert not deliver(db)
            assert db.execute(
                "SELECT tries,delivered FROM co.alerts WHERE id=%s", (first,)
            ).fetchone() == (1, None)
            time.sleep(1.2)
            assert deliver(db) and not deliver(db)
        assert sample(3, limit) is None
        assert db.execute(
            "SELECT resolved IS NOT NULL FROM co.alerts WHERE id=%s", (first,)
        ).fetchone() == (True,)
        assert sample(4, value) not in (None, first)
    messages = (
        httpx.get("http://127.0.0.1:18025/api/v1/messages", trust_env=False)
        .raise_for_status()
        .json()["messages"]
    )
    assert len(messages) == 2 and len({m["MessageID"] for m in messages}) == 2
    assert all(
        any(m["Subject"].startswith("H01 " + kind + " incident ") for m in messages)
        for kind in ("capacity", "low stock")
    )
    print(
        "PASS daily boundaries, recovery, reopening, simulated refusal and two distinct Mailpit messages"
    )
