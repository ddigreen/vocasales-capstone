"""Roles, scope, upload rules and CSV import (FR-1 to FR-6, NFR-8)."""

from dataclasses import replace

import pytest
from conftest import deals_csv, wav_bytes
from fastapi.testclient import TestClient

from api.main import create_app

ROLES = {"arman": "representative", "saule": "manager", "timur": "analyst", "olga": "administrator"}


# T-FR-01: no session -> 401 everywhere.
def test_every_route_needs_a_session(app):
    client = TestClient(app, headers={"X-Requested-With": "vocasales"})
    public = {"/api/health", "/api/auth/login", "/api/auth/logout", "/api/auth/demo-accounts", "/api/auth/demo-login"}
    checked = 0
    for path, methods in app.openapi()["paths"].items():
        if path in public:
            continue
        url = path.replace("{call_id}", "00000000-0000-0000-0000-000000000000").replace(
            "{job_id}", "00000000-0000-0000-0000-000000000000").replace("{finding_id}", "1").replace("{version}", "1")
        for method in methods:
            assert client.request(method, url).status_code == 401, (method, path)
            checked += 1
    assert checked >= 15


# T-FR-01: the permission matrix, role by role.
@pytest.mark.parametrize("method, path, allowed", [
    ("GET", "/api/deals", {"representative", "manager", "analyst"}),
    ("POST", "/api/deals/import", {"manager"}),
    ("GET", "/api/calls", {"representative", "manager", "analyst"}),
    ("POST", "/api/calls", {"representative"}),
    ("PATCH", "/api/findings/1", {"representative", "manager"}),
    ("GET", "/api/dashboard", {"manager", "analyst"}),
    ("GET", "/api/dashboard/export.csv", {"analyst"}),
    ("GET", "/api/records", {"administrator"}),
    ("PUT", "/api/records/retention", {"administrator"}),
    ("DELETE", "/api/records/calls/00000000-0000-0000-0000-000000000000", {"administrator"}),
])
def test_permission_matrix(sign_in, method, path, allowed):
    for user, role in ROLES.items():
        files = {"file": ("x", b"x")} if method == "POST" else None
        status = sign_in(user).request(method, path, files=files).status_code
        assert (status == 403) == (role not in allowed), (role, status)


# T-FR-02: an object outside the scope looks like a missing one, and lists contain no foreign rows.
def test_scope_of_a_call(processed_call, sign_in):
    call = processed_call()
    for user, expected in (("arman", 200), ("saule", 200), ("timur", 200), ("dana", 404), ("ilyas", 404), ("manager_b", 404)):
        client = sign_in(user)
        assert client.get(f"/api/calls/{call}").status_code == expected, user
        assert client.get(f"/api/calls/{call}/audio").status_code == expected, user
        assert len(client.get("/api/calls").json()) == (1 if expected == 200 else 0), user
    assert {d["source_key"] for d in sign_in("dana").get("/api/deals").json()} == {"D-3"}
    assert {d["source_key"] for d in sign_in("manager_b").get("/api/deals").json()} == {"B-1"}


def test_wrong_password_and_missing_header(app, sign_in):
    client = TestClient(app, headers={"X-Requested-With": "vocasales"})
    for email in ("arman@example.test", "nobody@example.test"):
        response = client.post("/api/auth/login", json={"email": email, "password": "wrong"})
        assert (response.status_code, response.json()["detail"]["code"]) == (401, "wrong_credentials")
    signed_in = sign_in("arman")
    del signed_in.headers["X-Requested-With"]
    assert signed_in.post("/api/auth/logout").json()["detail"]["code"] == "missing_header"


def test_demo_sign_in_is_closed_outside_demo_mode(app, db):
    db("UPDATE users SET is_demo = true")
    client = TestClient(app, headers={"X-Requested-With": "vocasales"})
    assert client.get("/api/auth/demo-accounts").json() == []
    assert client.post("/api/auth/demo-login", json={"email": "saule@example.test"}).status_code == 404


def test_passwords_and_sessions_are_stored_as_hashes(sign_in, db):
    client = sign_in("arman")
    assert all(r["password_hash"].startswith("$argon2id$") for r in db("SELECT password_hash FROM users"))
    assert client.cookies["vocasales_session"] not in {r["token_hash"] for r in db("SELECT token_hash FROM sessions")}


# T-FR-05, T-FR-06, T-NFR-08: every rejected upload gives 422 and leaves nothing behind.
@pytest.mark.parametrize("changes, code", [
    ({"consent_ref": "  "}, "consent_required"),
    ({"deal_id": ""}, "unknown_deal"),
    ({"deal_id": "D-999"}, "unknown_deal"),
    ({"deal_id": "D-3"}, "unknown_deal"),   # a colleague's deal
    ({"deal_id": "B-1"}, "unknown_deal"),   # another team's deal
    ({"language": "en"}, "language_required"),
    ({"recorded_at": "yesterday"}, "recorded_at_required"),
    ({"recorded_at": "2999-01-01T00:00:00Z"}, "recorded_in_future"),
    ({"audio": b"RIFF0000WAVEnot really audio"}, "unsupported_format"),
    ({"audio": b"OggS" + bytes(200), "file_name": "call.wav"}, "unsupported_format"),
    ({"audio": wav_bytes(seconds=1810, rate=100)}, "too_long"),
])
def test_rejected_uploads(upload, db, settings, changes, code):
    response = upload(**changes)
    assert (response.status_code, response.json()["detail"]["code"]) == (422, code)
    assert db("SELECT count(*) AS n FROM calls")[0]["n"] == 0
    assert not [p for p in settings.storage_dir.rglob("*") if p.is_file()]


def test_file_over_the_size_limit(upload):
    response = upload(audio=wav_bytes(1) + bytes(50 * 1024 * 1024))
    assert (response.status_code, response.json()["detail"]["code"]) == (422, "file_too_large")


def test_same_recording_cannot_be_uploaded_twice(upload):
    assert upload(recording_id="R-1").status_code == 202
    assert upload(recording_id="R-1").json()["detail"]["code"] == "duplicate_recording"


# T-FR-03: one bad row rejects the whole file and names the line.
def test_import_is_all_or_nothing(sign_in, db):
    good = [(f"X-{i}", "arman@example.test", "won", 10, "KZT", "2026-12-01") for i in range(99)]
    bad = ("X-99", "nobody@example.test", "maybe", "-5", "tenge", "01.12.2026")
    manager = sign_in("saule")
    detail = manager.post("/api/deals/import", files={"file": ("d.csv", deals_csv([*good, bad]))}).json()["detail"]
    assert {e["line"] for e in detail["errors"]} == {101}
    assert {e["field"] for e in detail["errors"]} == {"representative", "outcome", "amount", "currency", "close_date"}
    assert db("SELECT count(*) AS n FROM deals")[0]["n"] == 0


# T-FR-04: a repeated import changes nothing; a changed row updates the deal and is logged.
def test_import_twice_keeps_100_deals(sign_in, db):
    rows = [(f"X-{i}", "arman@example.test", "open", 10, "KZT", "2026-12-01") for i in range(100)]
    manager = sign_in("saule")

    def load(data):
        return manager.post("/api/deals/import", files={"file": ("d.csv", deals_csv(data))}).json()

    assert load(rows)["created"] == 100
    assert load(rows) == {"rows": 100, "created": 0, "updated": 0, "unchanged": 100}
    rows[7] = ("X-7", "arman@example.test", "lost", 10, "KZT", "2026-12-01")
    assert load(rows)["updated"] == 1
    assert db("SELECT count(*) AS n FROM deals")[0]["n"] == 100
    assert db("SELECT entity_id, details FROM audit_log WHERE action = 'deal.updated'") == [
        {"entity_id": "X-7", "details": {"outcome": ["open", "lost"]}}]


@pytest.mark.parametrize("content, code", [
    (b"deal_id,outcome\n1,won\n", "missing_column"), (b"", "missing_column"), ("Сделка".encode("cp1251"), "encoding")])
def test_import_of_a_wrong_file(sign_in, content, code):
    response = sign_in("saule").post("/api/deals/import", files={"file": ("d.csv", content)})
    assert response.status_code == 422
    assert response.json()["detail"]["errors"][0]["code"] == code


# The sign-in without a password is for the demonstration only.
def test_demo_sign_in_works_only_in_demo_mode_and_only_for_demo_accounts(app, settings, db):
    db("UPDATE users SET is_demo = true WHERE email = 'arman@example.test'")
    headers, arman, saule = {"X-Requested-With": "vocasales"}, {"email": "arman@example.test"}, {"email": "saule@example.test"}
    normal = TestClient(app, headers=headers)
    assert normal.get("/api/auth/demo-accounts").json() == []
    assert normal.post("/api/auth/demo-login", json=arman).status_code == 404
    with TestClient(create_app(replace(settings, demo_mode=True)), headers=headers) as demo:
        assert [a["email"] for a in demo.get("/api/auth/demo-accounts").json()] == ["arman@example.test"]
        assert demo.post("/api/auth/demo-login", json=saule).status_code == 404
        assert demo.post("/api/auth/demo-login", json=arman).status_code == 204
        assert demo.get("/api/auth/me").json()["role"] == "representative"


def test_sign_out_ends_the_session_on_the_server(sign_in):
    client = sign_in("arman")
    token = client.cookies.get("vocasales_session")
    assert client.post("/api/auth/logout").status_code == 204
    client.cookies.set("vocasales_session", token)
    assert client.get("/api/auth/me").status_code == 401
