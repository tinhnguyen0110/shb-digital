"""Google OAuth (persona KHÁCH D-56) — providers, start (redirect+state), callback (4 nhánh),
upsert idempotent, login password với account Google-only không 500.

Không gọi Google thật: exchange_code/fetch_userinfo monkeypatch tại app.auth.google.
"""

from __future__ import annotations

import uuid

import psycopg2
import psycopg2.errors
import pytest
from fastapi.testclient import TestClient

import app.auth.otp as otp_mod
from app import config
from app.auth import google as google_oauth
from app.auth.security import decode_token
from app.config import AUTH_COOKIE
from app.db.config import DATABASE_URL
from app.main import app

from .conftest import requires_db

client = TestClient(app)


@pytest.fixture
def google_on(monkeypatch):
    """Bật Google OAuth giả lập qua env-config (module attr — router/google đọc lúc gọi)."""
    monkeypatch.setattr(config, "AUTH_GOOGLE_ENABLED", True)
    monkeypatch.setattr(config, "GOOGLE_OAUTH_CLIENT_ID", "test-client-id")
    monkeypatch.setattr(config, "GOOGLE_OAUTH_CLIENT_SECRET", "test-secret")


def _fresh_sub() -> str:
    return f"sub-{uuid.uuid4().hex[:12]}"


# ── providers ──────────────────────────────────────────────────────────────


def test_providers_default_google_off():
    r = client.get("/api/auth/providers")
    assert r.status_code == 200
    assert r.json() == {"password": True, "google": False}


def test_providers_google_on(google_on):
    assert client.get("/api/auth/providers").json()["google"] is True


# ── /google/start ──────────────────────────────────────────────────────────


def test_start_disabled_503():
    r = client.get("/api/auth/google/start", follow_redirects=False)
    assert r.status_code == 503
    body = r.json()
    assert body["code"] == "auth_provider_disabled"
    assert set(body) == {"code", "message", "hint", "retryable"}  # envelope 4-field


def test_start_redirects_google_with_state_cookie(google_on):
    r = client.get("/api/auth/google/start", follow_redirects=False)
    assert r.status_code == 307
    loc = r.headers["location"]
    assert loc.startswith(google_oauth.GOOGLE_AUTH_URL)
    assert "client_id=test-client-id" in loc and "state=" in loc
    assert r.cookies.get("oauth_state")  # state cookie chống CSRF


# ── /google/callback ───────────────────────────────────────────────────────


def test_callback_missing_code_400(google_on):
    r = client.get("/api/auth/google/callback?state=x", follow_redirects=False)
    assert r.status_code == 400
    assert r.json()["code"] == "oauth_malformed"


def test_callback_state_mismatch_400(google_on):
    client.cookies.set("oauth_state", "expected")
    r = client.get("/api/auth/google/callback?code=abc&state=WRONG", follow_redirects=False)
    client.cookies.delete("oauth_state")
    assert r.status_code == 400
    assert r.json()["code"] == "oauth_state_mismatch"


def test_callback_google_error_502(google_on, monkeypatch):
    def _boom(code):
        raise google_oauth.GoogleOAuthError("token exchange failed")

    monkeypatch.setattr(google_oauth, "exchange_code", _boom)
    client.cookies.set("oauth_state", "st1")
    r = client.get("/api/auth/google/callback?code=abc&state=st1", follow_redirects=False)
    client.cookies.delete("oauth_state")
    assert r.status_code == 502
    assert r.json()["code"] == "oauth_google_failed"


@requires_db
def test_callback_happy_sets_jwt_cookie_and_creates_customer(google_on, monkeypatch):
    sub = _fresh_sub()
    monkeypatch.setattr(google_oauth, "exchange_code", lambda code: "access-ok")
    monkeypatch.setattr(google_oauth, "fetch_userinfo", lambda access: {"sub": sub, "email": f"{sub}@example.com"})
    client.cookies.set("oauth_state", "st2")
    r = client.get("/api/auth/google/callback?code=abc&state=st2", follow_redirects=False)
    client.cookies.delete("oauth_state")
    assert r.status_code == 307
    assert r.headers["location"] == config.FRONTEND_URL
    token = r.cookies.get(AUTH_COOKIE)
    assert token, "JWT cookie phải được set như login thường"
    claims = decode_token(token)
    assert claims and claims["role"] == "customer"  # khách MỚI → customer (D-56)
    assert claims["username"] == f"{sub}@example.com"
    # row thật trong DB: role customer, owner_id NULL (khách mới — intake S9 gắn sau), pass_hash NULL
    conn = psycopg2.connect(DATABASE_URL)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT role, owner_id, pass_hash FROM users WHERE google_sub=%s", (sub,))
            row = cur.fetchone()
    finally:
        conn.close()
    assert row == ("customer", None, None)


@requires_db
def test_upsert_idempotent_same_sub_same_user(google_on):
    sub = _fresh_sub()
    u1 = google_oauth.upsert_google_user(google_sub=sub, email=f"{sub}@example.com")
    u2 = google_oauth.upsert_google_user(google_sub=sub, email=f"{sub}@example.com")
    assert u1["id"] == u2["id"]
    assert u1["role"] == "customer"


@requires_db
def test_password_login_on_google_only_account_is_401_not_500(google_on):
    """Account Google-only (pass_hash NULL) mà login bằng password → 401 sạch (guard NULL)."""
    sub = _fresh_sub()
    u = google_oauth.upsert_google_user(google_sub=sub, email=f"{sub}@example.com")
    r = client.post("/api/auth/login", json={"username": u["username"], "password": "anything"})
    assert r.status_code == 401
    assert r.json()["code"] == "unauthorized"


# ── cross-path OTP (T19-2) ↔ Google (D-56) — review architect: lỗ username_key trước-đây-lý-thuyết
# giờ là ca HỆ THỐNG (mọi user OTP đều username=email) ──────────────────────────────────────────


def _fresh_otp_email(tag: str = "cross") -> str:
    return f"{tag}-{uuid.uuid4().hex[:12]}@example.com"


@pytest.fixture(autouse=True)
def _clean_otp_rate_limits():
    otp_mod.reset_rate_limits()
    yield
    otp_mod.reset_rate_limits()


@requires_db
def test_otp_then_google_verified_links_same_account(monkeypatch):
    """Chiều VỠ đã vá: OTP tạo account trước (username=email, google_sub NULL) → Google login
    sau CÙNG email, email_verified=True → LINK vào row cũ (KHÔNG tạo row 2, KHÔNG 500)."""
    email = _fresh_otp_email()
    monkeypatch.setattr(config, "FIXED_OTP_ACCOUNTS", {email: "808080"})
    code = otp_mod.issue(email)
    assert otp_mod.verify(email, code) is True
    otp_user = otp_mod.upsert_otp_user(email)

    google_user = google_oauth.upsert_google_user(google_sub=_fresh_sub(), email=email, email_verified=True)
    assert google_user["id"] == otp_user["id"]

    conn = psycopg2.connect(DATABASE_URL)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT count(*) FROM users WHERE username=%s", (email,))
            (n,) = cur.fetchone()
            cur.execute("SELECT google_sub FROM users WHERE id=%s", (otp_user["id"],))
            (google_sub_col,) = cur.fetchone()
    finally:
        conn.close()
    assert n == 1, "KHÔNG được tạo row thứ 2 cho cùng email — phải LINK vào row OTP cũ"
    assert google_sub_col is not None, "google_sub phải được gắn vào row cũ sau khi link"


@requires_db
def test_otp_then_google_unverified_raises_conflict_not_link_blind(monkeypatch):
    """email_verified=False → GoogleEmailConflict (sai-thì-tách), KHÔNG link mù — google_sub của
    row OTP cũ PHẢI vẫn NULL sau lần gọi thất bại này."""
    email = _fresh_otp_email()
    monkeypatch.setattr(config, "FIXED_OTP_ACCOUNTS", {email: "909090"})
    code = otp_mod.issue(email)
    assert otp_mod.verify(email, code) is True
    otp_user = otp_mod.upsert_otp_user(email)

    with pytest.raises(google_oauth.GoogleEmailConflict):
        google_oauth.upsert_google_user(google_sub=_fresh_sub(), email=email, email_verified=False)

    conn = psycopg2.connect(DATABASE_URL)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT google_sub FROM users WHERE id=%s", (otp_user["id"],))
            (google_sub_col,) = cur.fetchone()
    finally:
        conn.close()
    assert google_sub_col is None, "KHÔNG được link mù khi email chưa được Google verify"


@requires_db
def test_google_callback_unverified_conflict_returns_409_not_500(google_on, monkeypatch):
    """Đường THẬT qua HTTP: callback Google với email TRÙNG account OTP cũ + email_verified=False
    → 409 email_conflict envelope 4-field — KHÔNG BAO GIỜ được rơi ra 500 IntegrityError trần."""
    email = _fresh_otp_email("httpconflict")
    monkeypatch.setattr(config, "FIXED_OTP_ACCOUNTS", {email: "707070"})
    otp_code = otp_mod.issue(email)
    assert otp_mod.verify(email, otp_code) is True
    otp_mod.upsert_otp_user(email)

    monkeypatch.setattr(google_oauth, "exchange_code", lambda code: "access-ok")
    monkeypatch.setattr(
        google_oauth,
        "fetch_userinfo",
        lambda access: {"sub": _fresh_sub(), "email": email, "email_verified": False},
    )
    client.cookies.set("oauth_state", "conflict-state")
    r = client.get("/api/auth/google/callback?code=abc&state=conflict-state", follow_redirects=False)
    client.cookies.delete("oauth_state")
    assert r.status_code == 409
    body = r.json()
    assert body["code"] == "email_conflict"
    assert set(body) == {"code", "message", "hint", "retryable"}  # envelope 4-field, không traceback


@requires_db
def test_google_then_otp_same_account_regression(monkeypatch):
    """Chiều LÀNH (đã đúng trước review, giữ làm regression): Google trước, OTP sau cùng email →
    upsert_otp_user tìm thấy row Google (username=email) → CÙNG 1 user id, không tạo trùng."""
    email = _fresh_otp_email("lanh")
    sub = _fresh_sub()
    google_user = google_oauth.upsert_google_user(google_sub=sub, email=email, email_verified=True)

    monkeypatch.setattr(config, "FIXED_OTP_ACCOUNTS", {email: "606060"})
    code = otp_mod.issue(email)
    assert otp_mod.verify(email, code) is True
    otp_user = otp_mod.upsert_otp_user(email)
    assert otp_user["id"] == google_user["id"]


@requires_db
def test_upsert_google_race_username_conflict_recovers_link_not_500(monkeypatch):
    """Giả lập RACE THẬT (không self-confirming): buộc INSERT của upsert_google_user nổ
    UniqueViolation TẠI ĐÚNG thời điểm 1 luồng khác (OTP) vừa chiếm username=email — hàm PHẢI tự
    rollback + re-check + link, KHÔNG để lộ 500 ra ngoài."""
    email = _fresh_otp_email("race")
    sub = _fresh_sub()
    real_insert = google_oauth._insert_new_google_user
    state = {"fired": False}

    def _racy_insert(cur, email_norm, google_sub_arg):
        if not state["fired"]:
            state["fired"] = True
            monkeypatch.setattr(config, "FIXED_OTP_ACCOUNTS", {email_norm: "505050"})
            otp_code = otp_mod.issue(email_norm)
            assert otp_mod.verify(email_norm, otp_code) is True
            otp_mod.upsert_otp_user(email_norm)  # y hệt hệ quả thật của luồng khác THẮNG race: row đã CÓ
            raise psycopg2.errors.UniqueViolation("simulated race: username vừa bị chiếm bởi OTP")
        return real_insert(cur, email_norm, google_sub_arg)

    monkeypatch.setattr(google_oauth, "_insert_new_google_user", _racy_insert)
    google_user = google_oauth.upsert_google_user(google_sub=sub, email=email, email_verified=True)
    otp_user = otp_mod.upsert_otp_user(email)
    assert google_user["id"] == otp_user["id"]
    assert state["fired"] is True, "test phải thật sự kích hoạt được nhánh race — nếu không thì test rỗng"
