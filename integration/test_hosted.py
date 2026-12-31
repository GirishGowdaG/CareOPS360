"""Offline contract for the read-only Databricks Apps entry point."""

import hashlib
import json
import secrets

import pytest
from fastapi.testclient import TestClient

from hosted.server import create_app


def setup_roles(root):
    passwords = {role: secrets.token_urlsafe(18) for role in ("admin", "staff", "patient")}
    salts = {role: secrets.token_bytes(16) for role in passwords}
    (root / "roles.json").write_text(
        json.dumps(
            {
                role: {
                    "salt": salts[role].hex(),
                    "hash": hashlib.pbkdf2_hmac("sha256", pw.encode(), salts[role], 600000).hex(),
                }
                for role, pw in passwords.items()
            }
        )
    )
    return passwords


def signin(client, role, pw):
    headers = {"x-forwarded-email": "owner@example.org"}
    res = client.post("/v1/login", headers=headers, json={"role": role, "password": pw})
    assert res.status_code == 200
    return {**headers, "x-careops-session": res.json()["token"]}


def test_hosted_owner_only(tmp_path):
    (tmp_path / "owner.txt").write_text("owner@example.org")
    (tmp_path / "release.json").write_text(json.dumps({"day": "2026-12-30"}))
    passwords = setup_roles(tmp_path)
    with TestClient(create_app(tmp_path)) as client:
        path = "/v1/network"
        header = "x-forwarded-email"
        assert client.get(path).status_code == 401
        assert client.get(path, headers={header: "another@example.org"}).status_code == 403
        assert client.get(path, headers={header: "OWNER@example.org"}).status_code == 401
        response = client.get(path, headers=signin(client, "admin", passwords["admin"]))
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
    passwords = setup_roles(tmp_path)
    with TestClient(create_app(tmp_path)) as client:
        path = "/v1/ask"
        prompt = {"site": "H05", "audience": "patient", "question": "personal records"}
        assert client.post(path, json=prompt).status_code == 401
        owner = signin(client, "admin", passwords["admin"])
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


def test_three_logins(tmp_path):
    (tmp_path / "owner.txt").write_text("owner@example.org")
    sites = [{"site": f"H{i:02}", "paid": 99, "admissions": 12} for i in range(1, 11)]
    (tmp_path / "release.json").write_text(json.dumps({"day": "2027-01-01", "hospitals": sites}))
    passwords = setup_roles(tmp_path)
    with TestClient(create_app(tmp_path)) as client:
        for role in passwords:
            h = signin(client, role, passwords[role])
            rows = client.get("/v1/network", headers=h).json()["hospitals"]
            assert len(rows) == 10
            for row in rows:
                assert ("paid" in row) == (role == "admin")
                assert ("admissions" in row) == (role != "patient")
                for audience in ("staff", "patient"):
                    res = client.post(
                        "/v1/ask",
                        headers=h,
                        json={"site": row["site"], "audience": audience, "question": "hello"},
                    )
                    assert res.status_code == (200 if role in (audience, "admin") else 403)
            assert client.post("/v1/logout", headers=h).status_code == 200
            assert client.get("/v1/access", headers=h).status_code == 401


def test_staff_shift_reporting(tmp_path):
    (tmp_path / "owner.txt").write_text("owner@example.org")
    day = "2026-12-31"
    sites = [{"site": f"H{i:02}", "occupied": 7} for i in range(1, 11)]
    (tmp_path / "release.json").write_text(json.dumps({"day": day, "hospitals": sites}))
    passwords = setup_roles(tmp_path)
    with TestClient(create_app(tmp_path)) as client:
        roles = {r: signin(client, r, pw) for r, pw in passwords.items()}
        path = "/v1/shift"
        msg = {"day": day, "site": "H01", "shift": 0, "member": 1, "phase": "On duty", "done": 2}
        for role in ["admin", "patient"]:
            assert client.post(path, headers=roles[role], json=msg).status_code == 403
        staff = roles["staff"]
        for field, value, status in [("day", "stale", 409), ("shift", 3, 422), ("done", 7, 422)]:
            res = client.post(path, headers=staff, json={**msg, field: value})
            assert res.status_code == status
        for site in sites:
            for shift in range(3):
                for member in range(2):
                    body = dict(msg, site=site["site"], shift=shift, member=member)
                    assert client.post(path, headers=staff, json=body).status_code == 200
        msg.update(phase="Complete", done=4)
        assert client.post(path, headers=staff, json=msg).status_code == 200
        for role in ["patient", "staff"]:
            assert "shift_reports" not in client.get("/v1/network", headers=roles[role]).json()
        client.post("/v1/logout", headers=staff)
        reports = client.get("/v1/network", headers=roles["admin"]).json()["shift_reports"]
        assert len(reports) == 60
        assert reports["H01/0/1"] == {"phase": "Complete", "done": 4}
