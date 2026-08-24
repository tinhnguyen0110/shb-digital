"""[BACKEND] Test S19 T19-2 — FIXED_OTP_ACCOUNTS boot-refuse + endpoints /api/auth/otp/*.

plan_sprint_19.md T19-2 Verification: request+verify account ghim → JWT cookie + /api/me
role=customer · boot-refuse (email KHÔNG @example.test → raise ngay lúc parse, đại diện cho
"server không boot" — KHÔNG thử boot :8888 thật, đang live) · env rỗng → mọi email random OTP.

Không gọi SMTP thật: send_email monkeypatch tại app.notify.email (cùng pattern test_notify_t92.py
+ test_otp_t19_1.py — app/auth/otp.py import CỤC BỘ nên monkeypatch module nguồn có hiệu lực).
"""

from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient

import app.auth.otp as otp_mod
import app.notify.email as email_mod
from app import config
from app.auth.security import decode_token
from app.config import AUTH_COOKIE, FixedOtpConfigError, _parse_fixed_otp_accounts
from app.main import app

from .conftest import requires_db

client = TestClient(app)


def _fresh_email(tag: str = "t192") -> str:
    return f"{tag}-{uuid.uuid4().hex[:12]}@example.com"


@pytest.fixture(autouse=True)
def _clean_rate_limits():
    otp_mod.reset_rate_limits()
    yield
    otp_mod.reset_rate_limits()


@pytest.fixture
def mail_ok(monkeypatch):
    monkeypatch.setattr(email_mod, "send_email", lambda *a, **k: True)


@pytest.fixture
def fixed_account(monkeypatch):
    email = f"t192-{uuid.uuid4().hex[:10]}@example.test"
    code = "515151"
    monkeypatch.setattr(config, "FIXED_OTP_ACCOUNTS", {email: code})
    return email, code


# ── boot-time REFUSE (test hàm validate TRỰC TIẾP — KHÔNG thử boot :8888 thật, đang live) ──────


def test_boot_refuse_non_example_test_domain_raises():
    with pytest.raises(FixedOtpConfigError, match="ai-do@gmail.com"):
        _parse_fixed_otp_accounts("ai-do@gmail.com=123456")


def test_boot_refuse_message_names_the_bad_email_specifically():
    """Message PHẢI chỉ rõ email nào sai (không phải lỗi chung chung) — mọc thêm 1 entry tốt để
    chắc chắn KHÔNG bị nhầm sang entry đó."""
    with pytest.raises(FixedOtpConfigError) as exc_info:
        _parse_fixed_otp_accounts("ok@example.test=111111,real-owner@gmail.com=222222")
    assert "real-owner@gmail.com" in str(exc_info.value)


def test_boot_refuse_missing_equals_raises():
    with pytest.raises(FixedOtpConfigError):
        _parse_fixed_otp_accounts("not-a-valid-entry")


def test_boot_refuse_empty_code_raises():
    with pytest.raises(FixedOtpConfigError):
        _parse_fixed_otp_accounts("a@example.test=")


def test_valid_multiple_example_test_accounts_parsed():
    result = _parse_fixed_otp_accounts("a@example.test=111111,B@Example.Test=222222")
    assert result == {"a@example.test": "111111", "b@example.test": "222222"}


def test_empty_env_disables_feature_no_fixed_accounts():
    """env RỖNG = tính năng TẮT — {} nghĩa là MỌI email đều đi nhánh random OTP (otp.issue() đã
    unit-test nhánh này ở T19-1; ở đây chỉ xác nhận parse rỗng → dict rỗng, đúng input cho đó)."""
    assert _parse_fixed_otp_accounts("") == {}
    assert _parse_fixed_otp_accounts("   ") == {}


# ── endpoint /otp/request ───────────────────────────────────────────────────────────────────────


def test_otp_request_bad_email_400():
    r = client.post("/api/auth/otp/request", json={"email": "not-an-email"})
    assert r.status_code == 400
    assert r.json()["code"] == "bad_email"


@requires_db
def test_otp_request_fixed_account_ok_no_smtp_needed(fixed_account, monkeypatch):
    email, _code = fixed_account

    def _boom(*a, **k):
        raise AssertionError("account ghim KHÔNG được gọi send_email")

    monkeypatch.setattr(email_mod, "send_email", _boom)
    r = client.post("/api/auth/otp/request", json={"email": email})
    assert r.status_code == 200
    assert r.json() == {"ok": True}


@requires_db
def test_otp_request_channel_unavailable_503_when_no_smtp(monkeypatch):
    monkeypatch.delenv("SMTP_USER", raising=False)
    monkeypatch.delenv("SMTP_APP_PASSWORD", raising=False)
    email = _fresh_email("nosmtp")
    r = client.post("/api/auth/otp/request", json={"email": email})
    assert r.status_code == 503
    body = r.json()
    assert body["code"] == "otp_channel_unavailable"
    assert set(body) == {"code", "message", "hint", "retryable"}  # envelope 4-field


@requires_db
def test_otp_request_rate_limited_429(fixed_account):
    email, _code = fixed_account
    for _ in range(otp_mod._MAX_ISSUE_PER_WINDOW):
        r = client.post("/api/auth/otp/request", json={"email": email})
        assert r.status_code == 200
    r = client.post("/api/auth/otp/request", json={"email": email})
    assert r.status_code == 429
    assert r.json()["code"] == "otp_rate_limited"


# ── endpoint /otp/verify + round-trip JWT/me ────────────────────────────────────────────────────


@requires_db
def test_otp_verify_wrong_code_401_otp_invalid(fixed_account):
    email, code = fixed_account
    client.post("/api/auth/otp/request", json={"email": email})
    wrong = "000000" if code != "000000" else "111111"
    r = client.post("/api/auth/otp/verify", json={"email": email, "code": wrong})
    assert r.status_code == 401
    assert r.json()["code"] == "otp_invalid"


@requires_db
def test_otp_request_verify_happy_path_fixed_account_sets_cookie_and_me_role_customer(fixed_account, monkeypatch):
    email, code = fixed_account

    def _boom(*a, **k):
        raise AssertionError("account ghim KHÔNG được gọi send_email")

    monkeypatch.setattr(email_mod, "send_email", _boom)

    r1 = client.post("/api/auth/otp/request", json={"email": email})
    assert r1.status_code == 200

    r2 = client.post("/api/auth/otp/verify", json={"email": email, "code": code})
    assert r2.status_code == 200
    body = r2.json()
    assert body["user"]["username"] == email
    assert body["user"]["role"] == "customer"
    token = r2.cookies.get(AUTH_COOKIE)
    assert token, "JWT cookie phải được set y hệt login"
    claims = decode_token(token)
    assert claims and claims["role"] == "customer" and claims["username"] == email

    me = client.get("/api/me", cookies={AUTH_COOKIE: token})
    assert me.status_code == 200
    me_body = me.json()
    assert me_body["role"] == "customer"
    assert me_body["username"] == email


@requires_db
def test_otp_verify_random_code_round_trip_no_fixed_account(mail_ok):
    """env rỗng (không set fixed_account fixture) → nhánh random OTP, vẫn round-trip đủ qua
    endpoint thật (không chỉ unit-test issue()/verify() thuần như T19-1)."""
    email = _fresh_email("random")
    assert client.post("/api/auth/otp/request", json={"email": email}).status_code == 200
    # code random không lộ ra HTTP response (đúng thiết kế) — đọc thẳng hash DB để lấy plaintext
    # là KHÔNG thể (hash 1 chiều) → verify thông qua otp_mod.issue() lại là sai (sinh code MỚI,
    # vô hiệu code cũ). Thay vào đó: gọi issue() trực tiếp lấy code rồi POST verify qua HTTP —
    # xác nhận round-trip issue(service)->verify(endpoint) nhất quán.
    code = otp_mod.issue(email)  # invalidate request() ở trên, nhưng CÙNG là nhánh random — hợp lệ
    r = client.post("/api/auth/otp/verify", json={"email": email, "code": code})
    assert r.status_code == 200
    assert r.json()["user"]["role"] == "customer"


@requires_db
def test_otp_verify_idempotent_same_user_across_two_rounds(fixed_account, monkeypatch):
    """2 vòng issue+verify riêng biệt cho CÙNG email → CÙNG 1 user id (upsert idempotent, không
    tạo trùng account mỗi lần login OTP — khớp thiết kế upsert_google_user)."""
    email, code = fixed_account
    monkeypatch.setattr(email_mod, "send_email", lambda *a, **k: True)

    otp_mod.issue(email)  # vòng 1 — tạo challenge trước, account ghim chưa hề issue() lần nào
    r1 = client.post("/api/auth/otp/verify", json={"email": email, "code": code})
    assert r1.status_code == 200
    uid1 = decode_token(r1.cookies.get(AUTH_COOKIE))["sub"]

    r2 = client.post("/api/auth/otp/verify", json={"email": email, "code": code})
    assert r2.status_code == 401, "code đã dùng (chưa issue lại) — round 2 phải fail"

    code2 = otp_mod.issue(email)  # vòng mới
    assert code2 == code  # đúng — account ghim LUÔN cùng code (không phải bug, xác nhận hành vi)
    r3 = client.post("/api/auth/otp/verify", json={"email": email, "code": code2})
    assert r3.status_code == 200
    uid2 = decode_token(r3.cookies.get(AUTH_COOKIE))["sub"]
    assert uid1 == uid2


# ── OTP_ROLE_SEED_ACCOUNTS (T19-2c bổ sung — sếp chốt: bank staff cũng đi OTP, "role tự set DB") ──
# upsert_otp_user() chỉ set role LÚC TẠO row; row đã có (seed trước) → giữ NGUYÊN role đã seed.


@requires_db
def test_otp_admin_demo_seeded_role_gets_admin_jwt_and_passes_require_admin(monkeypatch):
    """admin-demo@example.test đã được seed_users() neo role='admin' TRƯỚC — OTP login email này
    (dù code ghim dùng riêng cho test, KHÔNG phải code thật trong .env) phải trả JWT role=admin
    VÀ cookie đó phải qua được 1 endpoint require_admin thật (GET /api/approvals)."""
    from app.db.seed_users import seed_users

    seed_users()  # idempotent — đảm bảo row neo role tồn tại bất kể trạng thái seed trước đó
    email = "admin-demo@example.test"
    code = "999999"
    monkeypatch.setattr(config, "FIXED_OTP_ACCOUNTS", {email: code})

    def _boom(*a, **k):
        raise AssertionError("account ghim KHÔNG được gọi send_email")

    monkeypatch.setattr(email_mod, "send_email", _boom)

    assert client.post("/api/auth/otp/request", json={"email": email}).status_code == 200
    r = client.post("/api/auth/otp/verify", json={"email": email, "code": code})
    assert r.status_code == 200
    assert r.json()["user"]["role"] == "admin"
    token = r.cookies.get(AUTH_COOKIE)
    assert token
    claims = decode_token(token)
    assert claims and claims["role"] == "admin"

    admin_resp = client.get("/api/approvals", cookies={AUTH_COOKIE: token})
    assert admin_resp.status_code == 200, "role=admin từ OTP phải qua được require_admin thật"


@requires_db
def test_otp_random_customer_email_not_seeded_still_gets_customer_role(monkeypatch):
    """Regression: seed OTP_ROLE_SEED_ACCOUNTS KHÔNG rò ra ngoài — 1 email KHÁC (không nằm trong
    danh sách neo role) vẫn nhận role mặc định 'customer' như trước bổ sung T19-2c."""
    from app.db.seed_users import seed_users

    seed_users()  # idempotent, không ảnh hưởng gì tới email random dưới đây
    email = _fresh_email("notseeded")
    code = "121212"
    monkeypatch.setattr(config, "FIXED_OTP_ACCOUNTS", {email: code})
    monkeypatch.setattr(email_mod, "send_email", lambda *a, **k: True)

    assert client.post("/api/auth/otp/request", json={"email": email}).status_code == 200
    r = client.post("/api/auth/otp/verify", json={"email": email, "code": code})
    assert r.status_code == 200
    assert r.json()["user"]["role"] == "customer"
