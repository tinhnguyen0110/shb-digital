"""[BACKEND] Test S19 T19-1 — OTP core (app/auth/otp.py) — TRỌNG TÂM cửa TỪ CHỐI.

Bám plan_sprint_19.md T19-1 Verification: brute-5-khoá · hết hạn · replay · cùng-shape-mọi-fail ·
fixed-code-không-lan · thêm channel-unavailable (fail-closed) + rate-limit (issue/verify).

Không gọi Google/SMTP thật: send_email monkeypatch tại app.notify.email (cùng pattern
test_notify_t92.py — otp.py import CỤC BỘ nên monkeypatch module nguồn có hiệu lực).
"""

from __future__ import annotations

import uuid

import psycopg2
import pytest

import app.auth.otp as otp_mod
import app.notify.email as email_mod
from app import config
from app.auth.otp import OtpChannelUnavailable, OtpRateLimited, issue, verify
from app.db.config import DATABASE_URL

from .conftest import requires_db


def _fresh_email(tag: str = "otp") -> str:
    return f"{tag}-{uuid.uuid4().hex[:12]}@example.com"


@pytest.fixture(autouse=True)
def _clean_rate_limits():
    """Hermetic: rate-limit in-process reset trước/sau mỗi test (email fresh mỗi test đã tự tách,
    reset thêm cho chắc — tránh leak nếu 1 test lỡ dùng lại địa chỉ)."""
    otp_mod.reset_rate_limits()
    yield
    otp_mod.reset_rate_limits()


@pytest.fixture
def mail_ok(monkeypatch):
    """Giả lập gửi mail THÀNH CÔNG (không cần SMTP thật) — đường KHÔNG-fixed cần cái này để qua
    được nhánh gửi trước khi ghi DB."""
    monkeypatch.setattr(email_mod, "send_email", lambda *a, **k: True)


@pytest.fixture
def fixed_account(monkeypatch):
    """1 account ghim email->code — path KHÔNG gửi mail (miễn nhiễm SMTP)."""
    email = _fresh_email("fixed")
    code = "424242"
    monkeypatch.setattr(config, "FIXED_OTP_ACCOUNTS", {email: code})
    return email, code


# ── happy path + pipeline đầy đủ trên CẢ 2 nhánh (random + fixed) ───────────────────────────────


@requires_db
def test_issue_verify_happy_path_random_code(mail_ok):
    email = _fresh_email()
    code = issue(email)
    assert len(code) == 6 and code.isdigit()
    assert verify(email, code) is True


@requires_db
def test_fixed_account_skips_mail_but_full_pipeline(fixed_account, monkeypatch):
    email, code = fixed_account
    called = {"n": 0}

    def _boom(*a, **k):
        called["n"] += 1
        raise AssertionError("account ghim KHÔNG được đi nhánh gửi mail")

    monkeypatch.setattr(email_mod, "send_email", _boom)
    returned = issue(email)
    assert returned == code, "issue() phải trả ĐÚNG code ghim, không sinh random"
    assert called["n"] == 0, "account ghim miễn nhiễm SMTP — send_email KHÔNG được gọi"
    # vẫn đi TRỌN pipeline: hash/TTL/single-use — verify đúng code 1 lần thì OK, replay lần 2 FAIL
    assert verify(email, code) is True
    assert verify(email, code) is False, "fixed code vẫn single-use — replay phải fail như code random"


# ── cửa TỪ CHỐI — trọng tâm T19-1 ────────────────────────────────────────────────────────────────


@requires_db
def test_verify_wrong_code_fails(mail_ok):
    email = _fresh_email()
    code = issue(email)
    wrong = "000000" if code != "000000" else "111111"
    assert verify(email, wrong) is False


@requires_db
def test_verify_brute_5_locks_even_correct_code_after(mail_ok):
    email = _fresh_email()
    code = issue(email)
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(5):
        assert verify(email, wrong) is False
    # cap LƯU DB (sống qua restart) — không phải chỉ đếm in-process: đọc thẳng cột `attempts`.
    conn = psycopg2.connect(DATABASE_URL)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT attempts FROM otp_challenges WHERE email=%s", (email,))
            (attempts,) = cur.fetchone()
    finally:
        conn.close()
    assert attempts == 5
    # đúng 5 lần sai đã KHOÁ challenge — lần thứ 6 dùng ĐÚNG code vẫn phải fail
    assert verify(email, code) is False


@requires_db
def test_issue_never_logs_plaintext_code(mail_ok, caplog):
    """Log chỉ ghi sự kiện 'OTP issued cho <email>' — KHÔNG BAO GIỜ ghi code (plan_sprint_19.md
    T19-1, mượn bài học AIConnect LogMailer = điểm-dở-cần-tránh)."""
    email = _fresh_email("nolog")
    with caplog.at_level("DEBUG"):
        code = issue(email)
        verify(email, "000000" if code != "000000" else "111111")  # 1 lần sai — cũng KHÔNG được log
    assert code not in caplog.text, "plaintext OTP code KHÔNG được xuất hiện trong bất kỳ log nào"


@requires_db
def test_verify_expired_fails(mail_ok):
    email = _fresh_email()
    code = issue(email)
    conn = psycopg2.connect(DATABASE_URL)
    try:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE otp_challenges SET expires_at = now() - interval '1 minute' WHERE email=%s",
                (email,),
            )
        conn.commit()
    finally:
        conn.close()
    assert verify(email, code) is False


@requires_db
def test_verify_replay_used_code_fails(mail_ok):
    email = _fresh_email()
    code = issue(email)
    assert verify(email, code) is True
    assert verify(email, code) is False, "code đã dùng (used_at set) — replay phải fail"


@requires_db
def test_verify_no_challenge_ever_issued_fails():
    """email chưa từng issue() → verify() không có row nào — fail CÙNG SHAPE (không lộ 'email lạ')."""
    email = _fresh_email("never")
    assert verify(email, "123456") is False


@requires_db
def test_all_fail_reasons_collapse_to_same_bool_shape(mail_ok):
    """Không phân biệt được lý do ra ngoài — mọi nhánh fail đều là `False` (bool), không exception,
    không message khác nhau (service KHÔNG trả gì khác ngoài True/False cho verify())."""
    email_wrong = _fresh_email("wrong")
    code_wrong = issue(email_wrong)
    bad = "000000" if code_wrong != "000000" else "111111"

    email_expired = _fresh_email("expired")
    code_expired = issue(email_expired)
    conn = psycopg2.connect(DATABASE_URL)
    try:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE otp_challenges SET expires_at = now() - interval '1 minute' WHERE email=%s",
                (email_expired,),
            )
        conn.commit()
    finally:
        conn.close()

    email_used = _fresh_email("used")
    code_used = issue(email_used)
    verify(email_used, code_used)  # tiêu thụ — used_at set

    email_never = _fresh_email("never2")

    results = [
        verify(email_wrong, bad),
        verify(email_expired, code_expired),
        verify(email_used, code_used),
        verify(email_never, "123456"),
    ]
    assert results == [False, False, False, False]
    assert all(isinstance(r, bool) for r in results)


# ── fixed-code KHÔNG lan sang email ngoài danh sách ─────────────────────────────────────────────


@requires_db
def test_fixed_code_does_not_leak_to_other_email(fixed_account, mail_ok):
    fixed_email, fixed_code = fixed_account
    other_email = _fresh_email("other")
    other_code = issue(other_email)  # KHÔNG nằm trong FIXED_OTP_ACCOUNTS → phải sinh random
    assert other_code != fixed_code, "email ngoài danh sách KHÔNG được nhận code ghim của account khác"
    assert verify(other_email, fixed_code) is False, "code ghim của account khác KHÔNG verify được cho email này"


# ── kênh gửi fail-closed (channel unavailable) ──────────────────────────────────────────────────


@requires_db
def test_issue_no_smtp_env_raises_channel_unavailable_no_row_created(monkeypatch):
    monkeypatch.delenv("SMTP_USER", raising=False)
    monkeypatch.delenv("SMTP_APP_PASSWORD", raising=False)
    email = _fresh_email("nosmtp")
    with pytest.raises(OtpChannelUnavailable):
        issue(email)
    _assert_no_row(email)


@requires_db
def test_issue_smtp_send_error_midway_raises_channel_unavailable_no_row_created(monkeypatch):
    monkeypatch.setenv("SMTP_USER", "sender@gmail.com")
    monkeypatch.setenv("SMTP_APP_PASSWORD", "app16charspass")

    def _boom(*a, **k):
        raise OSError("mạng chết giữa chừng")

    monkeypatch.setattr(email_mod.smtplib, "SMTP_SSL", _boom)
    email = _fresh_email("smtperr")
    with pytest.raises(OtpChannelUnavailable):
        issue(email)
    _assert_no_row(email)


def _assert_no_row(email: str) -> None:
    conn = psycopg2.connect(DATABASE_URL)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT count(*) FROM otp_challenges WHERE email=%s", (email,))
            (n,) = cur.fetchone()
    finally:
        conn.close()
    assert n == 0, "channel-unavailable phải fail-closed HOÀN TOÀN — không được tạo challenge"


# ── rate-limit in-process (request + verify) ────────────────────────────────────────────────────


@requires_db
def test_issue_rate_limit_raises_after_max(fixed_account):
    email, _code = fixed_account
    for _ in range(otp_mod._MAX_ISSUE_PER_WINDOW):
        issue(email)  # account ghim — không cần mock mail
    with pytest.raises(OtpRateLimited):
        issue(email)


@requires_db
def test_verify_rate_limit_blocks_after_max_without_hitting_db(mail_ok, monkeypatch):
    email = _fresh_email("ratelimit")
    issue(email)
    calls = {"n": 0}
    real_connect = otp_mod.psycopg2.connect

    def _counting_connect(*a, **k):
        calls["n"] += 1
        return real_connect(*a, **k)

    monkeypatch.setattr(otp_mod.psycopg2, "connect", _counting_connect)
    for _ in range(otp_mod._MAX_VERIFY_PER_WINDOW):
        verify(email, "000000")
    assert calls["n"] == otp_mod._MAX_VERIFY_PER_WINDOW, "mỗi lần trong ngân sách phải thật sự chạm DB"
    result = verify(email, "000000")
    assert result is False
    assert calls["n"] == otp_mod._MAX_VERIFY_PER_WINDOW, "lần VƯỢT ngân sách không được chạm DB nữa"


# ── giá trị biên ─────────────────────────────────────────────────────────────────────────────────


@requires_db
def test_code_all_zeros_is_a_valid_accepted_value(monkeypatch):
    """000000 (zero-pad) là giá trị HỢP LỆ — không có special-case loại trừ nó."""
    email = _fresh_email("zero")
    monkeypatch.setattr(config, "FIXED_OTP_ACCOUNTS", {email: "000000"})
    monkeypatch.setattr(email_mod, "send_email", lambda *a, **k: (_ for _ in ()).throw(AssertionError("no mail")))
    code = issue(email)
    assert code == "000000"
    assert verify(email, "000000") is True
