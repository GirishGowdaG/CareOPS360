from datetime import date

import pytest

from pipeline.network import DAY, SITES, calculate, demand, generate, verify_scores
from pipeline.network_model import predict

END = date(2026, 12, 30)


def example():
    return {s: generate(s, END) for s in SITES}


def test_daily_network():
    data = example()
    metrics = calculate(data, END)
    assert len(metrics) == 10
    for s, m in metrics.items():
        assert m["site"] == s and m["day"] == str(END)
        assert m["admissions"] == demand(s, END)
        assert 0.6 <= m["occupancy"] <= 1
        assert m["source_rows"] == sum(map(len, data[s].values()))
    data["H01"]["events"] = data["H02"]["events"]
    with pytest.raises(ValueError, match="snapshot"):
        calculate(data, END)
    del data["H01"]
    with pytest.raises(ValueError, match="incomplete"):
        calculate(data, END)


class Probe:
    def fit(self, x, y):
        assert len(x) == len(y) == 10 * sum(338 - h for h in range(1, 8))
        assert max(y) == 99
        assert 1000 not in y

    def predict(self, x):
        assert len(x) == 70
        assert x[0][-1] == 99
        return [row[-1] for row in x]


def test_forecast_calendar_and_controls():
    prior = {("H01", END - 6 * DAY): 99, ("H01", END + DAY): 1000}
    scores = predict(END, calculate(example(), END), prior, "rf", Probe())
    assert scores[0]["day"] == "2026-12-31"
    assert scores[-1]["day"] == "2027-01-06"
    for invalid in [scores[:-1], scores[1:] + scores[1:2]]:
        with pytest.raises(ValueError, match="seven dates"):
            verify_scores(invalid, END)
    for key, value in [
        ("forecast", -1),
        ("forecast", float("nan")),
        ("model", "mixed"),
        ("cutoff", "old"),
    ]:
        with pytest.raises(ValueError, match="invalid forecast"):
            verify_scores([{**scores[0], key: value}, *scores[1:]], END)
