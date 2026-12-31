"""Offline contract for the read-only Databricks Apps entry point."""

import json

import pytest
from fastapi.testclient import TestClient

from hosted.server import create_app


def test_hosted_owner_only(tmp_path):
    (tmp_path / "owner.txt").write_text("owner@example.org")
    (tmp_path / "release.json").write_text(json.dumps({"day": "2026-12-30"}))
    with TestClient(create_app(tmp_path)) as client:
        path = "/v1/network"
        header = "x-forwarded-email"
        assert client.get(path).status_code == 401
        assert client.get(path, headers={header: "another@example.org"}).status_code == 403
        response = client.get(path, headers={header: "OWNER@example.org"})
        assert response.status_code == 200
        assert response.json() == {"day": "2026-12-30"}
        assert "no-store" in response.headers["cache-control"]
        assert client.get("/release.json").status_code == 404
        assert client.get("/owner.txt").status_code == 404


def test_empty_owner(tmp_path):
    (tmp_path / "owner.txt").write_text("")
    with pytest.raises(ValueError, match="Missing owner"):
        create_app(tmp_path)


def test_guide_requires_owner_and_selected_site(tmp_path):
    (tmp_path / "owner.txt").write_text("owner@example.org")
    (tmp_path / "release.json").write_text(json.dumps({"hospitals": [{"site": "H05"}]}))
    with TestClient(create_app(tmp_path)) as client:
        path = "/v1/ask"
        prompt = {"site": "H05", "audience": "patient", "question": "free beds"}
        assert client.post(path, json=prompt).status_code == 401
        owner = {"x-forwarded-email": "owner@example.org"}
        assert (
            client.post(
                path, json=prompt, headers={**owner, "sec-fetch-site": "cross-site"}
            ).status_code
            == 403
        )
        assert client.post(path, json=prompt, headers=owner).json()["source"] is None
        assert client.post(path, json={**prompt, "site": "H06"}, headers=owner).status_code == 404
        assert (
            client.post(path, json={**prompt, "audience": "admin"}, headers=owner).status_code
            == 422
        )


def test_chat_identity_is_server_scoped(tmp_path):
    (tmp_path / "owner.txt").write_text("owner@example.org")
    (tmp_path / "release.json").write_text(json.dumps({"hospitals": [{"site": "H05"}]}))
    grants = {f"{role}@example.org": {"role": role, "site": "H05"} for role in ("patient", "staff")}
    (tmp_path / "chat-access.json").write_text(json.dumps(grants))
    with TestClient(create_app(tmp_path)) as client:
        for email, scope in grants.items():
            headers = {"x-forwarded-email": email}
            assert client.get("/v1/access", headers=headers).json() == scope
            assert client.get("/v1/network", headers=headers).status_code == 403
            prompt = {"question": "personal records", "site": "H05", "audience": scope["role"]}
            assert client.post("/v1/ask", headers=headers, json=prompt).status_code == 200
            for change in (
                {"site": "H01"},
                {"audience": "staff" if scope["role"] == "patient" else "patient"},
            ):
                assert (
                    client.post("/v1/ask", headers=headers, json={**prompt, **change}).status_code
                    == 403
                )
