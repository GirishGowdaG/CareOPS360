"""Named dashboard identities must stay separate from legacy chat-only grants."""

import json

from fastapi.testclient import TestClient

from hosted.server import create_app


def test_named_scopes(tmp_path):
    (tmp_path / "owner.txt").write_text("owner@example.org")
    sites = [f"H{i:02}" for i in range(1, 11)]
    grants = {
        f"{role}{s.lower()}@example.org": {"site": s, "role": role}
        for s in sites
        for role in ("staff", "patient")
    }
    (tmp_path / "dashboard-access.json").write_text(json.dumps(grants))
    (tmp_path / "release.json").write_text(
        json.dumps(
            {
                "day": "2027-01-01",
                "wards": {"sensitive": True},
                "hospitals": [{"site": s, "occupied": 3, "finance": 300} for s in sites],
            }
        )
    )
    client = TestClient(create_app(tmp_path))
    for email, grant in grants.items():
        h = {"x-forwarded-email": email}
        result = client.post("/v1/workspace-login", headers=h)
        assert result.status_code == 200
        h["x-careops-session"] = result.json()["token"]
        payload = client.get("/v1/network", headers=h).json()
        expected = {"site": grant["site"]}
        if grant["role"] == "staff":
            expected["occupied"] = 3
        assert payload["hospitals"] == [expected] and "wards" not in payload
        h["x-forwarded-email"] = "stranger@example.org"
        assert client.get("/v1/network", headers=h).status_code == 401
    assert client.post("/v1/workspace-login", headers=h).status_code == 403
