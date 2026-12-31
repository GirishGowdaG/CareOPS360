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
