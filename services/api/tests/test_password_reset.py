import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import auth  # noqa: E402
import auth_router  # noqa: E402
import email_service  # noqa: E402
import main as api  # noqa: E402

EMAIL, PASSWORD = "reset.me@example.com", "old-password-1"


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("SUPPLIERS_DB_PATH", str(tmp_path / "suppliers.json"))
    monkeypatch.setenv("AUTH_DB_PATH", str(tmp_path / "auth.json"))
    monkeypatch.setattr(auth, "SECRET_KEY", "test-secret")
    sent: list[tuple[str, str]] = []
    monkeypatch.setattr(auth_router, "send_password_reset_email", lambda to, token, minutes: sent.append((to, token)))
    with TestClient(api.app) as c:
        c.sent = sent
        assert c.post("/users", json={"email": EMAIL, "password": PASSWORD}).status_code == 201
        yield c


def login(client, password=PASSWORD, email=EMAIL):
    return client.post("/auth/login", data={"username": email, "password": password})


def bearer(client):
    return {"Authorization": f"Bearer {login(client).json()['access_token']}"}


def test_forgot_password_answers_the_same_for_known_and_unknown_emails(client):
    known = client.post("/auth/forgot-password", json={"email": EMAIL})
    unknown = client.post("/auth/forgot-password", json={"email": "nobody@example.com"})
    assert known.status_code == unknown.status_code == 200
    assert known.json() == unknown.json()
    assert [to for to, _ in client.sent] == [EMAIL]  # only the real account got an email


def test_forgot_password_skips_inactive_users(client):
    client.post("/users", json={"email": "off@example.com", "password": "whatever-123", "is_active": False})
    assert client.post("/auth/forgot-password", json={"email": "off@example.com"}).status_code == 200
    assert client.sent == []


def test_reset_flow_changes_the_password_and_the_token_is_single_use(client):
    client.post("/auth/forgot-password", json={"email": EMAIL.upper()})  # email is case-insensitive
    token = client.sent[-1][1]
    res = client.post("/auth/reset-password", json={"token": token, "new_password": "new-password-2"})
    assert res.status_code == 200
    assert login(client, PASSWORD).status_code == 401
    assert login(client, "new-password-2").status_code == 200
    again = client.post("/auth/reset-password", json={"token": token, "new_password": "third-password-3"})
    assert again.status_code == 400
    assert login(client, "new-password-2").status_code == 200


def test_reset_retires_existing_sessions_and_login_issues_a_new_token(client):
    old = bearer(client)
    assert client.get("/auth/me", headers=old).status_code == 200
    client.post("/auth/forgot-password", json={"email": EMAIL})
    client.post("/auth/reset-password", json={"token": client.sent[-1][1], "new_password": "new-password-2"})
    assert client.get("/auth/me", headers=old).status_code == 401
    new = {"Authorization": f"Bearer {login(client, 'new-password-2').json()['access_token']}"}
    assert client.get("/auth/me", headers=new).status_code == 200


def test_reset_token_lasts_15_minutes_by_default():
    import user_store
    assert user_store.RESET_TOKEN_MINUTES == 15


def test_reset_rejects_unknown_token_and_short_password(client):
    assert client.post("/auth/reset-password", json={"token": "nope", "new_password": "new-password-2"}).status_code == 400
    client.post("/auth/forgot-password", json={"email": EMAIL})
    token = client.sent[-1][1]
    assert client.post("/auth/reset-password", json={"token": token, "new_password": "short"}).status_code == 422
    # A rejected short password must not burn the token.
    assert client.post("/auth/reset-password", json={"token": token, "new_password": "new-password-2"}).status_code == 200


def test_new_request_revokes_the_previous_token(client):
    client.post("/auth/forgot-password", json={"email": EMAIL})
    client.post("/auth/forgot-password", json={"email": EMAIL})
    old, new = client.sent[0][1], client.sent[1][1]
    assert client.post("/auth/reset-password", json={"token": old, "new_password": "new-password-2"}).status_code == 400
    assert client.post("/auth/reset-password", json={"token": new, "new_password": "new-password-2"}).status_code == 200


def test_expired_token_is_rejected(client):
    client.post("/auth/forgot-password", json={"email": EMAIL})
    token = client.sent[-1][1]
    store = api.app.state.user_store
    store.resets.update({"expires_at": (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat()}, doc_ids=[store.resets.all()[0].doc_id])
    assert client.post("/auth/reset-password", json={"token": token, "new_password": "new-password-2"}).status_code == 400


def test_token_is_stored_hashed(client):
    client.post("/auth/forgot-password", json={"email": EMAIL})
    token = client.sent[-1][1]
    assert token not in json.dumps(api.app.state.user_store.resets.all())


def test_change_password(client):
    headers = bearer(client)
    assert client.post("/auth/change-password", json={"current_password": PASSWORD, "new_password": "new-password-2"}).status_code == 401  # no token
    wrong = client.post("/auth/change-password", headers=headers, json={"current_password": "wrong-pass", "new_password": "new-password-2"})
    assert wrong.status_code == 400  # not 401: a typo must not end the session
    same = client.post("/auth/change-password", headers=headers, json={"current_password": PASSWORD, "new_password": PASSWORD})
    assert same.status_code == 400
    short = client.post("/auth/change-password", headers=headers, json={"current_password": PASSWORD, "new_password": "short"})
    assert short.status_code == 422
    ok = client.post("/auth/change-password", headers=headers, json={"current_password": PASSWORD, "new_password": "new-password-2"})
    assert ok.status_code == 200
    # The old token is retired; the one in the response works.
    assert client.get("/auth/me", headers=headers).status_code == 401
    assert client.get("/auth/me", headers={"Authorization": f"Bearer {ok.json()['access_token']}"}).status_code == 200
    assert login(client, PASSWORD).status_code == 401
    assert login(client, "new-password-2").status_code == 200


def test_email_is_not_sent_and_the_link_is_not_logged_without_an_api_key(monkeypatch, caplog):
    monkeypatch.delenv("RESEND_API_KEY", raising=False)
    monkeypatch.delenv("DEV_LOG_EMAILS", raising=False)
    assert email_service.send_password_reset_email("a@example.com", "tok", 30) is False
    assert "/reset-password?token=tok" not in caplog.text  # a live reset link must not end up in logs


def test_dev_flag_logs_the_link_for_local_development(monkeypatch, caplog):
    monkeypatch.delenv("RESEND_API_KEY", raising=False)
    monkeypatch.setenv("DEV_LOG_EMAILS", "1")
    assert email_service.send_password_reset_email("a@example.com", "tok", 30) is False
    assert "/reset-password?token=tok" in caplog.text


def test_resend_request_shape(monkeypatch):
    monkeypatch.setenv("RESEND_API_KEY", "re_test")
    monkeypatch.setenv("APP_BASE_URL", "https://app.example.com/")
    captured = {}

    class FakeResponse:
        status = 200
        def __enter__(self): return self
        def __exit__(self, *a): return False

    def fake_urlopen(req, timeout):
        captured["req"], captured["body"] = req, json.loads(req.data)
        return FakeResponse()

    monkeypatch.setattr(email_service.urllib.request, "urlopen", fake_urlopen)
    assert email_service.send_password_reset_email("a@example.com", "tok", 30) is True
    assert captured["req"].get_header("Authorization") == "Bearer re_test"
    assert captured["body"]["to"] == ["a@example.com"]
    assert "https://app.example.com/reset-password?token=tok" in captured["body"]["text"]


def test_reset_for_a_deleted_account_is_a_clean_400(client):
    client.post("/auth/forgot-password", json={"email": EMAIL})
    token = client.sent[-1][1]
    client.delete("/users/1", headers=bearer(client))  # the account is removed after the link was issued
    res = client.post("/auth/reset-password", json={"token": token, "new_password": "brand-new-pass-1"})
    assert res.status_code == 400 and "invalid or has expired" in res.json()["detail"]
