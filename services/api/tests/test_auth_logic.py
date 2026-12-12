"""Auth category: every endpoint of the authentication API (auth, users, profiles).

These tests exercise the *logic*: the endpoint functions are called directly against an in-memory
TinyDB store, so there is no HTTP, JSON or status-line serialisation involved. A rejected request
shows up as the HTTPException (or pydantic ValidationError) the endpoint raises.

Per endpoint: one happy-path test, one edge-case test, one failure-mode test.
"""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from fastapi import BackgroundTasks, HTTPException
from jose import jwt
from pydantic import ValidationError
from tinydb import TinyDB
from tinydb.storages import MemoryStorage

import auth
import auth_router as r
import user_store as us
from user_store import UserStore

PASSWORD = "password-123"


@pytest.fixture
def store():
    s = UserStore(TinyDB(storage=MemoryStorage))
    yield s
    s.close()


@pytest.fixture
def request_(store):
    return SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(user_store=store)))


@pytest.fixture
def make_user(store):
    def make(email="ana@example.com", password=PASSWORD, role="user", is_active=True, **profile):
        return store.create_user(r.UserCreate(email=email, password=password, role=role, is_active=is_active, **profile))
    return make


def as_current(store, user):
    """What `Depends(get_current_user)` would hand to the endpoint."""
    return store.get_auth_user(user["id"])


def login_form(email, password):
    return SimpleNamespace(username=email, password=password)


def status_of(exc_info):
    return exc_info.value.status_code


# ---------------------------------------------------------------- password helpers
def test_hash_and_verify_password_round_trip():
    stored = auth.hash_password("s3cret-pass")
    assert stored.startswith("pbkdf2_sha256$")
    assert auth.verify_password("s3cret-pass", stored)


def test_hash_is_salted_so_equal_passwords_hash_differently():
    assert auth.hash_password("same-password") != auth.hash_password("same-password")


@pytest.mark.parametrize("stored", ["", "not-a-hash", "a$b$c$d", "pbkdf2_sha256$x$zz$00"])
def test_verify_password_rejects_malformed_hashes_instead_of_crashing(stored):
    assert auth.verify_password("anything", stored) is False


def test_verify_password_rejects_the_wrong_password():
    assert not auth.verify_password("wrong", auth.hash_password("right-password"))


# ---------------------------------------------------------------- POST /auth/login
def test_login_returns_a_token_for_the_user(request_, make_user):
    user = make_user()
    out = r.login(login_form("ana@example.com", PASSWORD), request_)
    claims = jwt.decode(out["access_token"], "test-secret", algorithms=["HS256"])
    assert out["token_type"] == "bearer"
    assert claims["sub"] == str(user["id"]) and claims["pv"] == 0


def test_login_email_is_case_insensitive(request_, make_user):
    make_user("Mixed.Case@Example.com")
    assert r.login(login_form("MIXED.case@example.COM", PASSWORD), request_)["access_token"]


@pytest.mark.parametrize("email,password,active", [
    ("ana@example.com", "wrong-password", True),   # wrong password
    ("ghost@example.com", PASSWORD, True),         # unknown account
    ("ana@example.com", PASSWORD, False),          # deactivated account
])
def test_login_failure_gives_the_same_401_for_every_cause(request_, make_user, email, password, active):
    make_user(is_active=active)
    with pytest.raises(HTTPException) as exc:
        r.login(login_form(email, password), request_)
    assert status_of(exc) == 401 and exc.value.detail == "Incorrect email or password"


def test_login_without_a_signing_key_is_a_503_not_a_401(request_, make_user, monkeypatch):
    make_user()
    monkeypatch.setattr(auth, "SECRET_KEY", None)
    with pytest.raises(HTTPException) as exc:
        r.login(login_form("ana@example.com", PASSWORD), request_)
    assert status_of(exc) == 503


# ---------------------------------------------------------------- POST /auth/forgot-password
def test_forgot_password_stores_a_hashed_token_and_queues_one_email(request_, store, make_user):
    make_user()
    background = BackgroundTasks()
    out = r.forgot_password(r.ForgotPasswordRequest(email="ana@example.com"), request_, background)
    assert out == {"message": r.FORGOT_PASSWORD_MESSAGE}
    assert len(background.tasks) == 1
    token = background.tasks[0].args[1]
    stored = store.resets.all()[0]
    assert stored["token_hash"] != token and stored["token_hash"] == us._token_hash(token)  # only the hash is kept


def test_forgot_password_does_not_reveal_whether_the_email_exists(request_, make_user):
    make_user()
    known, unknown = BackgroundTasks(), BackgroundTasks()
    a = r.forgot_password(r.ForgotPasswordRequest(email="ana@example.com"), request_, known)
    b = r.forgot_password(r.ForgotPasswordRequest(email="nobody@example.com"), request_, unknown)
    assert a == b and len(known.tasks) == 1 and unknown.tasks == []


def test_forgot_password_gives_inactive_accounts_no_token(request_, store, make_user):
    make_user(is_active=False)
    background = BackgroundTasks()
    r.forgot_password(r.ForgotPasswordRequest(email="ana@example.com"), request_, background)
    assert background.tasks == [] and store.resets.all() == []


def test_forgot_password_rejects_an_invalid_email_address():
    with pytest.raises(ValidationError):
        r.ForgotPasswordRequest(email="not-an-email")


def test_a_second_forgot_request_revokes_the_first_token(request_, store, make_user):
    user = make_user()
    first = store.create_reset_token(user["id"])
    second = store.create_reset_token(user["id"])
    assert store.consume_reset_token(first) is None
    assert store.consume_reset_token(second) == user["id"]


# ---------------------------------------------------------------- POST /auth/reset-password
def test_reset_password_sets_the_new_password(request_, store, make_user):
    user = make_user()
    token = store.create_reset_token(user["id"])
    out = r.reset_password(r.ResetPasswordRequest(token=token, new_password="brand-new-pass"), request_)
    assert "Password updated" in out["message"]
    assert r.login(login_form("ana@example.com", "brand-new-pass"), request_)["access_token"]


def test_reset_token_is_single_use_and_retires_old_tokens(request_, store, make_user):
    user = make_user()
    old_jwt = auth.create_access_token(user["id"], 0)
    token = store.create_reset_token(user["id"])
    r.reset_password(r.ResetPasswordRequest(token=token, new_password="brand-new-pass"), request_)
    with pytest.raises(HTTPException) as again:
        r.reset_password(r.ResetPasswordRequest(token=token, new_password="another-pass-1"), request_)
    assert status_of(again) == 400
    with pytest.raises(HTTPException) as stale:  # the pre-reset JWT no longer works
        auth.get_current_user(request_, old_jwt)
    assert status_of(stale) == 401


def test_reset_password_rejects_an_expired_token(request_, store, make_user, monkeypatch):
    user = make_user()
    token = store.create_reset_token(user["id"])
    monkeypatch.setattr(us, "datetime", SimpleNamespace(
        now=lambda tz=None: datetime.now(timezone.utc) + timedelta(hours=1), fromisoformat=datetime.fromisoformat))
    with pytest.raises(HTTPException) as exc:
        r.reset_password(r.ResetPasswordRequest(token=token, new_password="brand-new-pass"), request_)
    assert status_of(exc) == 400 and store.get_auth_user(user["id"])["token_version"] == 0


def test_reset_password_rejects_unknown_tokens_and_deleted_accounts(request_, store, make_user):
    with pytest.raises(HTTPException) as unknown:
        r.reset_password(r.ResetPasswordRequest(token="made-up", new_password="brand-new-pass"), request_)
    user = make_user()
    token = store.create_reset_token(user["id"])
    store.delete_user(user["id"])
    with pytest.raises(HTTPException) as deleted:
        r.reset_password(r.ResetPasswordRequest(token=token, new_password="brand-new-pass"), request_)
    assert status_of(unknown) == status_of(deleted) == 400


def test_reset_password_enforces_the_minimum_length():
    with pytest.raises(ValidationError):
        r.ResetPasswordRequest(token="t", new_password="short")


# ---------------------------------------------------------------- POST /auth/change-password
def test_change_password_updates_it_and_returns_a_fresh_token(request_, store, make_user):
    user = make_user()
    out = r.change_password(r.ChangePasswordRequest(current_password=PASSWORD, new_password="changed-pass-1"), request_, as_current(store, user))
    assert out["token_type"] == "bearer"
    assert r.login(login_form("ana@example.com", "changed-pass-1"), request_)["access_token"]
    assert jwt.decode(out["access_token"], "test-secret", algorithms=["HS256"])["pv"] == 1


def test_change_password_retires_older_tokens_but_not_the_new_one(request_, store, make_user):
    user = make_user()
    old = auth.create_access_token(user["id"], 0)
    out = r.change_password(r.ChangePasswordRequest(current_password=PASSWORD, new_password="changed-pass-1"), request_, as_current(store, user))
    assert auth.get_current_user(request_, out["access_token"])["id"] == user["id"]
    with pytest.raises(HTTPException) as exc:
        auth.get_current_user(request_, old)
    assert status_of(exc) == 401


@pytest.mark.parametrize("current,new,message", [
    ("wrong-current", "changed-pass-1", "Current password is incorrect."),
    (PASSWORD, PASSWORD, "The new password must be different from the current one."),
])
def test_change_password_refuses_with_a_400_that_is_not_a_session_expiry(request_, store, make_user, current, new, message):
    user = make_user()
    with pytest.raises(HTTPException) as exc:
        r.change_password(r.ChangePasswordRequest(current_password=current, new_password=new), request_, as_current(store, user))
    assert status_of(exc) == 400 and exc.value.detail == message


def test_change_password_for_an_account_deleted_meanwhile_is_a_401(request_, store, make_user):
    user = make_user()
    current = as_current(store, user)
    store.delete_user(user["id"])
    with pytest.raises(HTTPException) as exc:
        r.change_password(r.ChangePasswordRequest(current_password=PASSWORD, new_password="changed-pass-1"), request_, current)
    assert status_of(exc) == 401


# ---------------------------------------------------------------- get_current_user (guards every protected route)
def test_get_current_user_resolves_a_valid_token(request_, make_user):
    user = make_user()
    assert auth.get_current_user(request_, auth.create_access_token(user["id"]))["email"] == "ana@example.com"


def test_get_current_user_rejects_expired_forged_and_malformed_tokens(request_, make_user, monkeypatch):
    user = make_user()
    expired = jwt.encode({"sub": str(user["id"]), "pv": 0, "exp": datetime.now(timezone.utc) - timedelta(minutes=1)}, "test-secret", algorithm="HS256")
    forged = jwt.encode({"sub": str(user["id"]), "pv": 0}, "other-secret", algorithm="HS256")
    no_sub = jwt.encode({"pv": 0}, "test-secret", algorithm="HS256")
    for token in (expired, forged, no_sub, "garbage"):
        with pytest.raises(HTTPException) as exc:
            auth.get_current_user(request_, token)
        assert status_of(exc) == 401


def test_get_current_user_rejects_a_token_for_a_deleted_user(request_, store, make_user):
    user = make_user()
    token = auth.create_access_token(user["id"])
    store.delete_user(user["id"])
    with pytest.raises(HTTPException) as exc:
        auth.get_current_user(request_, token)
    assert status_of(exc) == 401


# ---------------------------------------------------------------- GET /auth/me
def test_me_returns_email_role_and_profile(request_, store, make_user):
    user = make_user(name="Ana", phone="123")
    out = r.get_me(request_, as_current(store, user))
    assert out["email"] == "ana@example.com" and out["role"] == "user"
    assert out["profile"]["name"] == "Ana" and out["profile"]["phone"] == "123"


def test_me_for_a_user_without_a_profile_has_profile_none(request_, store, make_user):
    user = make_user()
    store.profiles.truncate()
    assert r.get_me(request_, as_current(store, user))["profile"] is None


def test_me_never_exposes_the_password_hash(request_, store, make_user):
    out = r.get_me(request_, as_current(store, make_user()))
    assert "hassed_password" not in str(out)


# ---------------------------------------------------------------- POST /users
def test_create_user_returns_the_public_record_with_a_profile(request_, store):
    out = r.create_user(r.UserCreate(email="new@example.com", password=PASSWORD, name="New"), request_)
    assert out["email"] == "new@example.com" and out["role"] == "user" and out["is_active"] is True
    assert "hassed_password" not in out
    assert store.get_profile(out["id"])["name"] == "New"


def test_create_user_lowercases_the_email_and_hashes_the_password(request_, store):
    out = r.create_user(r.UserCreate(email="Loud@Example.COM", password=PASSWORD), request_)
    assert out["email"] == "loud@example.com"
    assert store.get_auth_user(out["id"])["hassed_password"] != PASSWORD


def test_create_user_duplicate_email_is_a_409_even_with_other_casing(request_, make_user):
    make_user("dup@example.com")
    with pytest.raises(HTTPException) as exc:
        r.create_user(r.UserCreate(email="DUP@example.com", password=PASSWORD), request_)
    assert status_of(exc) == 409


@pytest.mark.parametrize("fields", [
    {"email": "bad", "password": PASSWORD},
    {"email": "a@example.com", "password": "short"},
    {"email": "a@example.com", "password": PASSWORD, "role": "superuser"},
    {"email": "a@example.com", "password": PASSWORD, "unknown_field": 1},
])
def test_create_user_input_rules(fields):
    with pytest.raises(ValidationError):
        r.UserCreate(**fields)


# ---------------------------------------------------------------- GET /users/
def test_list_users_lets_an_admin_see_everyone(request_, store, make_user):
    admin = make_user("admin@example.com", role="admin")
    make_user("b@example.com")
    out = r.list_users(request_, as_current(store, admin))
    assert {u["email"] for u in out} == {"admin@example.com", "b@example.com"}


def test_list_users_includes_inactive_accounts_and_hides_secrets(request_, store, make_user):
    admin = make_user("admin@example.com", role="admin")
    make_user("off@example.com", is_active=False)
    out = r.list_users(request_, as_current(store, admin))
    assert any(not u["is_active"] for u in out)
    assert all("hassed_password" not in u and "token_version" not in u for u in out)


def test_list_users_refuses_non_admins(request_, store, make_user):
    with pytest.raises(HTTPException) as exc:
        r.list_users(request_, as_current(store, make_user()))
    assert status_of(exc) == 403


# ---------------------------------------------------------------- GET /users/{id}
def test_get_user_lets_a_user_read_their_own_record(request_, store, make_user):
    user = make_user()
    assert r.get_user(user["id"], request_, as_current(store, user))["email"] == "ana@example.com"


def test_get_user_lets_an_admin_read_anyone(request_, store, make_user):
    admin, other = make_user("admin@example.com", role="admin"), make_user("b@example.com")
    assert r.get_user(other["id"], request_, as_current(store, admin))["email"] == "b@example.com"


def test_get_user_refuses_other_users_and_reports_missing_ones(request_, store, make_user):
    a, b = make_user("a@example.com"), make_user("b@example.com")
    with pytest.raises(HTTPException) as forbidden:
        r.get_user(b["id"], request_, as_current(store, a))
    admin = make_user("admin@example.com", role="admin")
    with pytest.raises(HTTPException) as missing:
        r.get_user(9999, request_, as_current(store, admin))
    assert status_of(forbidden) == 403 and status_of(missing) == 404


# ---------------------------------------------------------------- PUT /users
def test_update_user_changes_only_the_given_fields(request_, store, make_user):
    user = make_user()
    out = r.update_user(r.UserUpdate(is_active=False), request_, as_current(store, user))
    assert out["is_active"] is False and out["email"] == "ana@example.com"


def test_update_user_lowercases_the_email_and_rehashes_a_new_password(request_, store, make_user):
    user = make_user()
    r.update_user(r.UserUpdate(email="NEW@Example.com", password="rotated-pass-9"), request_, as_current(store, user))
    assert r.login(login_form("new@example.com", "rotated-pass-9"), request_)["access_token"]


def test_update_user_only_an_admin_may_change_a_role(request_, store, make_user):
    user = make_user()
    with pytest.raises(HTTPException) as exc:
        r.update_user(r.UserUpdate(role="admin"), request_, as_current(store, user))
    assert status_of(exc) == 403 and store.get_user(user["id"])["role"] == "user"
    admin = make_user("admin@example.com", role="admin")
    assert r.update_user(r.UserUpdate(role="manager"), request_, as_current(store, admin))["role"] == "manager"


def test_update_user_for_an_account_deleted_meanwhile_is_a_404(request_, store, make_user):
    user = make_user()
    current = as_current(store, user)
    store.delete_user(user["id"])
    with pytest.raises(HTTPException) as exc:
        r.update_user(r.UserUpdate(is_active=True), request_, current)
    assert status_of(exc) == 404


def test_update_user_input_rules():
    with pytest.raises(ValidationError):
        r.UserUpdate(password="short")


# ---------------------------------------------------------------- DELETE /users/{id}
def test_delete_user_lets_a_user_delete_themselves(request_, store, make_user):
    user = make_user()
    assert r.delete_user(user["id"], request_, as_current(store, user)) == {"deleted": True}
    assert store.get_user(user["id"]) is None


def test_delete_user_by_an_admin_also_removes_the_profile(request_, store, make_user):
    admin, other = make_user("admin@example.com", role="admin"), make_user("b@example.com", name="B")
    r.delete_user(other["id"], request_, as_current(store, admin))
    assert store.get_profile(other["id"]) is None


def test_delete_user_refuses_other_users_and_reports_missing_ones(request_, store, make_user):
    a, b = make_user("a@example.com"), make_user("b@example.com")
    with pytest.raises(HTTPException) as forbidden:
        r.delete_user(b["id"], request_, as_current(store, a))
    admin = make_user("admin@example.com", role="admin")
    with pytest.raises(HTTPException) as missing:
        r.delete_user(9999, request_, as_current(store, admin))
    assert status_of(forbidden) == 403 and status_of(missing) == 404
    assert store.get_user(b["id"]) is not None


# ---------------------------------------------------------------- GET /profiles/me
def test_get_my_profile_returns_the_stored_fields(request_, store, make_user):
    user = make_user(name="Ana", address="Calle 1")
    out = r.get_my_profile(request_, as_current(store, user))
    assert out["name"] == "Ana" and out["address"] == "Calle 1" and out["user_id"] == user["id"]


def test_get_my_profile_leaves_unset_fields_as_none(request_, store, make_user):
    user = make_user()
    assert r.get_my_profile(request_, as_current(store, user))["phone"] is None


def test_get_my_profile_without_a_profile_is_a_404(request_, store, make_user):
    user = make_user()
    store.profiles.truncate()
    with pytest.raises(HTTPException) as exc:
        r.get_my_profile(request_, as_current(store, user))
    assert status_of(exc) == 404


# ---------------------------------------------------------------- PUT /profiles/me
def test_update_my_profile_saves_the_new_values(request_, store, make_user):
    user = make_user(name="Ana")
    out = r.update_my_profile(r.ProfileUpdate(name="Ana M.", phone="555"), request_, as_current(store, user))
    assert out["name"] == "Ana M." and out["phone"] == "555"


def test_update_my_profile_keeps_fields_that_were_not_sent(request_, store, make_user):
    user = make_user(name="Ana", phone="123")
    out = r.update_my_profile(r.ProfileUpdate(address="Calle 2"), request_, as_current(store, user))
    assert out["name"] == "Ana" and out["phone"] == "123" and out["address"] == "Calle 2"


def test_update_my_profile_creates_the_profile_when_it_is_missing(request_, store, make_user):
    user = make_user()
    store.profiles.truncate()
    assert r.update_my_profile(r.ProfileUpdate(name="Late"), request_, as_current(store, user))["name"] == "Late"


@pytest.mark.parametrize("fields", [{"name": ""}, {"role": "admin"}])
def test_update_my_profile_rejects_empty_names_and_unknown_fields(fields):
    with pytest.raises(ValidationError):
        r.ProfileUpdate(**fields)
