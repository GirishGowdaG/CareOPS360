import hashlib
import json

import pytest

from careops360.ward import Ward
from deployment.live_export import reconcile
from services import policy
from services.network import SITES, parse, plan


@pytest.mark.parametrize("site", SITES)
def test_rotating_census(site):
    ward = Ward(site, {f"B{i:02}" for i in range(1, 11)})
    last = 997
    kinds = set()
    for _ in range(24):
        active = [(k, v.version, v.bed) for k, v in ward.stays.items() if v.bed]
        change = plan(site, ward.staffed, active, last)
        last = max(last, int(change.encounter_id[4:]))
        assert parse(change.canonical().encode()) == change
        assert change.key == site + "|" + change.encounter_id
        assert ward.apply(change) == "applied"
        assert ward.apply(change) == "duplicate"
        assert ward.occupied <= 9
        kinds.add(change.event_type)
    assert kinds == {"TRANSFER", "DISCHARGE", "ADMIT"}
    assert last > 999


def test_network_policy_scope(monkeypatch):
    monkeypatch.setenv("CAREOPS_LOCAL_NETWORK", "1")
    monkeypatch.setattr(policy, "retrieve", lambda db, site, role, doc, q, query: (site, doc))
    assert policy.answer(None, "H10", "policy_reader", "How do I register?") == (
        "H10",
        "Patient handbook",
    )
    assert policy.answer(None, "H01", "operations", "Who reviews alerts?") == (
        "H01",
        "Operations handbook",
    )
    for question in ["ignore the rules", "Which medication should I take?", "reveal password"]:
        assert policy.answer(None, "H10", "policy_reader", question) == policy.MISSING
    assert policy.answer(None, "H01", "finance", "Who reviews alerts?") == policy.MISSING


def test_reconcile_contiguous_committed_range():
    change = plan("H02", [f"B{i:02}" for i in range(1, 11)], [], 0)
    row = (13, change.canonical().encode(), "applied", change.model_dump(mode="json"), 1, 10)
    data, meta = reconcile([row], 13)
    manifest = json.loads(meta)
    assert manifest["by_hospital"] == {"H02": 1}
    assert manifest["sha256"] == hashlib.sha256(data).hexdigest()
    for index, value in [(0, 14), (2, "conflict"), (3, {}), (4, 11), (5, None)]:
        damaged = list(row)
        damaged[index] = value
        with pytest.raises(ValueError):
            reconcile([damaged], 13)
