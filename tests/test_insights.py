from datetime import date

import pytest

from hosted.assistant import answer, converse
from pipeline.insights import insights
from pipeline.network import SITES, calculate, generate


def sample():
    day = date(2026, 12, 30)
    feeds = {s: generate(s, day) for s in SITES}
    metrics = calculate(feeds, day)
    return [
        {
            **metrics[s],
            **insights(s, day, feeds[s], metrics[s]),
            "scores": [{"forecast": 12, "day": "2026-12-31"}],
        }
        for s in SITES
    ]


def test_insight_totals():
    rows = sample()
    assert len({a["id"] for r in rows for a in r["assets"]}) == 30
    for row in rows:
        assert row["free"] + row["occupied"] == 10
        assert row["occupied"] + row["discharges"] == row["admissions"]
        assert len(row["history"]) == 14
        assert row["history"][-1]["count"] == row["admissions"]
        assert row["paid"] / row["billed"] == pytest.approx(row["collection"])
        assert row["rejected"] / row["claims"] == pytest.approx(row["rejection"])
        assert row["tests"] == 5 and 0 <= row["over_four"] <= row["tests"]
        assert row["units"] + row["used"] == 2


def test_role_scoped_retrieval_and_fallback():
    row = sample()[-1]

    def fail(*args):
        raise RuntimeError("model offline")

    for q in [
        "How many beds are free?",
        "forecast",
        "repair ticket",
        "my dose",
        "H01 registration",
        "what does my diagnosis mean?",
    ]:
        assert answer("patient", row, q, fail)["source"] is None
    assert "H10" in answer("patient", row, "registration", fail)["source"]
    assert "receipt" in answer("patient", row, "bill", fail)["answer"]
    assert "service" in answer("staff", row, "Which service is due?", fail)["answer"]
    assert (
        "duty operations manager"
        in answer("staff", row, "Who reviews capacity alerts?", fail)["answer"]
    )
    assert answer("staff", row, "free beds", fail)["mode"] == "Source excerpt"
    assert "invented" not in answer("staff", row, "inventory", lambda *_: "invented")["answer"]

    def exact(topic, passage):
        assert "private" not in topic
        return passage

    reply = answer("staff", row, "private peak demand", exact)
    assert reply["mode"] == "Grounded ML answer"
    assert "2026-12-30" in reply["source"] and "12" in reply["answer"]


def test_contextual_chat():
    row = sample()[0]
    row["scores"] = [{"forecast": n, "day": f"2027-01-0{n}", "baseline": 3} for n in range(1, 8)]

    def select(question, previous, entries):
        assert previous == "need assistance"
        assert all(item[0] not in {"Billing", "Claims review"} for item in entries)
        return [0, 1]

    result = converse(
        "staff", row, "How about the second day?", "admissions forecast", planner=select
    )
    assert "2027-01-02" in result["answer"]
    assert "2027-01-03" not in result["answer"]
    result = converse("staff", row, "what do I do now?", "need assistance", planner=select)
    assert ";" in result["source"]
