"""Release checks for the ten-site synthetic notebook."""

from datetime import date

import pytest

from pipeline.lake import drift, pack, sample, schema_of
from pipeline.network import DAY, SITES, calculate, demand

DAY0 = date(2026, 12, 31)


def test_star_and_department_change():
    from json import loads

    for day, sk in [(date(2026, 6, 30), 1), (date(2026, 7, 1), 2)]:
        batch = pack(day, sample(day))
        assert len(batch) == 10
        for site, cutoff, payload, body, n in batch:
            records = loads(payload)
            assert cutoff == day
            assert len(records['fact_encounters']) == n == demand(site, day)
            assert loads(body)['admissions'] == n
            assert {r['department_sk'] for r in records['fact_encounters']} == {sk}
            assert records['dim_department'][0]['end'] == records['dim_department'][1]['start']
            for prefix in ('fact_', 'dim_'):
                tables = [v for k, v in records.items() if k.startswith(prefix)]
                assert len(tables) == 7
                for rows in tables:
                    assert schema_of(rows).startswith("ARRAY<STRUCT<")


def test_coverage_and_rejection():
    data = sample(DAY0)
    assert set(calculate(data, DAY0)) == set(SITES)
    data['H10']['events'].pop()
    with pytest.raises(ValueError):
        pack(DAY0, data)
    with pytest.raises(ValueError):
        pack(DAY0 - DAY, data)
    del data['H10']
    with pytest.raises(ValueError):
        pack(DAY0, data)


def test_demand_monitor():
    assert drift([10] * 365) == 0
    assert drift([10] * 358 + [12] * 7) == 20
    assert drift([10] * 358 + [8] * 7) == -20
    with pytest.raises(ValueError):
        drift([10] * 364)
