"""[BACKEND] Test S19 T19-2c — OTP log-fallback tạm (lệnh user 24/8, ĐẢO một phần fail-closed
T19-1, CÓ PHANH). plan_sprint_19.md T19-2c Verification:

flag OFF → OtpChannelUnavailable y cũ · flag ON + không SMTP → issue OK + caplog CÓ code +
challenge verify được end-to-end · flag ON + SMTP mock CÓ → gửi mail, caplog KHÔNG có code ·
account ghim không bị ảnh hưởng nhánh nào.

Không gọi SMTP thật: send_email monkeypatch tại app.notify.email (cùng pattern các file test_otp
khác — otp.py import CỤC BỘ nên monkeypatch module nguồn có hiệu lực).
"""

from __future__ import annotations

import uuid

import pytest

import app.auth.otp as otp_mod
import app.notify.email as email_mod
from app import config
from app.auth.otp import OtpChannelUnavailable, issue, verify

from .conftest import requires_db


def _fresh_email(tag: str = "t192c") -> str:
    return f"{tag}-{uuid.uuid4().hex[:12]}@example.com"


@pytest.fixture(autouse=True)
def _clean_rate_limits():
    otp_mod.reset_rate_limits()
    yield
    otp_mod.reset_rate_limits()


@pytest.fixture(autouse=True)
def _no_real_smtp_env(monkeypatch):
    """Baseline SẠCH cho mọi test trong file này: KHÔNG có SMTP thật trong env (máy dev đang chạy
    có thể có .env với SMTP_USER/SMTP_APP_PASSWORD thật — phải xoá trong monkeypatch context để
    'flag ON + không SMTP' test đúng nghĩa, không lẫn SMTP thật của máy)."""
    monkeypatch.delenv("SMTP_USER", raising=False)
    monkeypatch.delenv("SMTP_APP_PASSWORD", raising=False)


# ── flag OFF (default) — 0 đổi hành vi so với T19-1 ─────────────────────────────────────────────


@requires_db
def test_flag_off_no_smtp_still_raises_channel_unavailable(monkeypatch):
    monkeypatch.setattr(config, "OTP_LOG_FALLBACK", False)
    email = _fresh_email("offnosmtp")
    with pytest.raises(OtpChannelUnavailable):
        issue(email)


# ── flag ON + KHÔNG SMTP → log-fallback kích hoạt ───────────────────────────────────────────────


@requires_db
def test_flag_on_no_smtp_issues_ok_logs_code_and_verifies_end_to_end(monkeypatch, caplog):
    monkeypatch.setattr(config, "OTP_LOG_FALLBACK", True)
    email = _fresh_email("onnosmtp")
    with caplog.at_level("WARNING", logger="auth.otp"):
        code = issue(email)
    assert len(code) == 6 and code.isdigit()
    assert f"[DEV-OTP] {email}" in caplog.text
    assert code in caplog.text, "code PHẢI xuất hiện trong log — đây LÀ cơ chế phát mã tạm"
    assert verify(email, code) is True, "challenge tạo bởi log-fallback phải verify được y hệt mail thật"


@requires_db
def test_flag_on_no_smtp_never_calls_send_email(monkeypatch):
    """Log-fallback KHÔNG được đi qua đường mail — send_email() không hề được gọi."""
    monkeypatch.setattr(config, "OTP_LOG_FALLBACK", True)

    def _boom(*a, **k):
        raise AssertionError("log-fallback KHÔNG được gọi send_email")

    monkeypatch.setattr(email_mod, "send_email", _boom)
    email = _fresh_email("onnosmtp2")
    issue(email)  # không raise = không đụng send_email (mock sẽ raise nếu bị gọi)


# ── SMTP CÓ cấu hình → fallback KHÔNG BAO GIỜ kích hoạt, kể cả flag ON ──────────────────────────


@requires_db
def test_flag_on_but_smtp_configured_mail_wins_no_code_in_log(monkeypatch, caplog):
    monkeypatch.setattr(config, "OTP_LOG_FALLBACK", True)
    monkeypatch.setenv("SMTP_USER", "sender@gmail.com")
    monkeypatch.setenv("SMTP_APP_PASSWORD", "app16charspass")
    monkeypatch.setattr(email_mod, "send_email", lambda *a, **k: True)
    email = _fresh_email("onsmtp")
    with caplog.at_level("WARNING", logger="auth.otp"):
        code = issue(email)
    assert "[DEV-OTP]" not in caplog.text, "SMTP có cấu hình → KHÔNG được đi nhánh log-fallback"
    assert code not in caplog.text, "code KHÔNG BAO GIỜ được vào log khi mail thắng"


@requires_db
def test_flag_on_smtp_configured_but_send_fails_still_channel_unavailable_not_log_fallback(monkeypatch):
    """SMTP CÓ cấu hình nhưng GỬI LỖI giữa chừng → vẫn fail-closed (OtpChannelUnavailable) như
    T19-1, KHÔNG âm thầm rơi về log-fallback dù flag ON — 'SMTP có cấu hình' tự nó đã tắt fallback,
    bất kể kết quả gửi thành hay bại."""
    monkeypatch.setattr(config, "OTP_LOG_FALLBACK", True)
    monkeypatch.setenv("SMTP_USER", "sender@gmail.com")
    monkeypatch.setenv("SMTP_APP_PASSWORD", "app16charspass")
    monkeypatch.setattr(email_mod, "send_email", lambda *a, **k: False)
    email = _fresh_email("onsmtpfail")
    with pytest.raises(OtpChannelUnavailable):
        issue(email)


# ── account ghim (FIXED_OTP_ACCOUNTS) không bị ảnh hưởng bởi flag/SMTP ──────────────────────────


@requires_db
def test_fixed_account_unaffected_by_log_fallback_flag_either_way(monkeypatch):
    email = _fresh_email("fixed")
    fixed_code = "313131"
    monkeypatch.setattr(config, "FIXED_OTP_ACCOUNTS", {email: fixed_code})

    def _boom(*a, **k):
        raise AssertionError("account ghim KHÔNG được gọi send_email dù flag ở trạng thái nào")

    monkeypatch.setattr(email_mod, "send_email", _boom)

    for flag in (False, True):
        monkeypatch.setattr(config, "OTP_LOG_FALLBACK", flag)
        code = issue(email)
        assert code == fixed_code, f"flag={flag}: account ghim vẫn phải trả ĐÚNG code ghim"


# ── T27 blocker 25/8: hint KHÔNG được chỉ vào con đường cũng đang chết ─────────────────────────


def test_otp_unavailable_hint_stops_offering_demo_accounts_when_they_are_off(monkeypatch):
    """Ca THẬT (blocker 25/8): server dựng THIẾU `FIXED_OTP_ACCOUNTS` → tài khoản ghim TẮT hết, mà
    hint vẫn mời *"hoặc tài khoản demo (@example.test) nếu bạn là tester"*. Người vừa gõ đúng
    `admin-demo@example.test` — **đúng thứ hint bảo dùng** — rồi bị từ chối, nên họ quay ra tìm lỗi
    ở phía mình. **Hint chỉ vào đường đang chết còn tệ hơn không có hint**: nó tiêu thời gian người
    đọc vào một hướng đã biết trước là hỏng."""
    from app.auth.router import _otp_unavailable_hint

    monkeypatch.setattr(config, "FIXED_OTP_ACCOUNTS", {})
    hint = _otp_unavailable_hint()
    assert "example.test" not in hint or "KHÔNG khả dụng" in hint, f"vẫn mời tài khoản demo đã tắt: {hint!r}"
    assert "Google" in hint, "phải còn chỉ ra đường CÒN SỐNG"


def test_otp_unavailable_hint_still_offers_demo_accounts_when_they_are_on(monkeypatch):
    """Chiều ngược: env CÓ tài khoản ghim → hint phải VẪN mời chúng. Sửa lỗi chữ không được biến
    thành xoá luôn gợi ý đúng ở trạng thái nó đúng."""
    from app.auth.router import _otp_unavailable_hint

    monkeypatch.setattr(config, "FIXED_OTP_ACCOUNTS", {"admin-demo@example.test": "333333"})
    hint = _otp_unavailable_hint()
    assert "@example.test" in hint and "KHÔNG khả dụng" not in hint
