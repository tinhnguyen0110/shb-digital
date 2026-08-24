"""App-level config — JWT + auth. Không hardcode secret (đọc env, default dev-only).

DATABASE_URL vẫn ở app/db/config.py (nguồn DB). File này lo phần auth/JWT.
"""

from __future__ import annotations

import os

# JWT: HS256, secret từ env. Default CHỈ cho dev/demo on-premise (1 lệnh compose) — PROD thật
# đặt JWT_SECRET qua env. Không commit secret thật (D-12 .env gitignored).
# `_DEFAULT_JWT_SECRET` tách hằng riêng để `app/runtime_security.py` so được "secret có còn là
# default không" mà KHÔNG chép lại chuỗi lần hai (chép = mai đổi default ở đây thì boot-check
# lặng lẽ hết tác dụng — đúng lớp lỗi 2-nguồn-sự-thật).
_DEFAULT_JWT_SECRET = "shb-digital-dev-secret-change-in-prod"
JWT_SECRET = os.environ.get("JWT_SECRET", _DEFAULT_JWT_SECRET)
JWT_ALG = "HS256"
JWT_TTL_SECONDS = int(os.environ.get("JWT_TTL_SECONDS", str(12 * 3600)))  # 12h ca làm việc

# Cookie mang JWT (EventSource không set header — CONTRACT §1 · streaming-sse §4)
AUTH_COOKIE = "shb_token"


def _env_bool(name: str, default: bool = False) -> bool:
    """Parse env bool: '1'/'true'/'yes'/'on' (case-insensitive) = True."""
    v = os.environ.get(name)
    if v is None:
        return default
    return v.strip().lower() in ("1", "true", "yes", "on")


# DEV_SKIP_AUTH (D-39): ON → mọi request = admin (bỏ login, dev/demo nội bộ tiện). Default OFF
# (an toàn — phải bật tường minh qua env). PROD/demo thật KHÔNG set. Boot log cảnh báo khi ON.
DEV_SKIP_AUTH = _env_bool("DEV_SKIP_AUTH", default=False)

# Claims admin seed trả thẳng khi DEV_SKIP_AUTH ON (không cần cookie/JWT). sub uuid lấy DB lúc dùng.
DEV_ADMIN_CLAIMS = {"username": "admin", "role": "admin"}

# ── Google OAuth (cửa phát JWT THÊM cho persona KHÁCH D-56 — port pattern có sẵn, người cấp env) ──
# Default OFF: thiếu env → app chạy y hệt cũ (login user/pass + DEV_SKIP_AUTH). Đọc các giá trị này
# qua module attr (`config.AUTH_GOOGLE_ENABLED`) để test monkeypatch được — KHÔNG from-import.
AUTH_GOOGLE_ENABLED = _env_bool("AUTH_GOOGLE_ENABLED", default=False)
GOOGLE_OAUTH_CLIENT_ID = os.environ.get("GOOGLE_OAUTH_CLIENT_ID", "")
GOOGLE_OAUTH_CLIENT_SECRET = os.environ.get("GOOGLE_OAUTH_CLIENT_SECRET", "")
GOOGLE_OAUTH_REDIRECT_URI = os.environ.get(
    "GOOGLE_OAUTH_REDIRECT_URI", "http://localhost:8000/api/auth/google/callback"
)
# FE redirect về sau callback (cookie đã set; cookie theo host, không phân biệt port → localhost OK)
FRONTEND_URL = os.environ.get("FRONTEND_URL", "http://localhost:5173")

# Secure flag cho MỌI cookie auth (login + google + oauth_state). Default OFF (dev http).
# Deploy https (digital.tinhdev.com) → đặt COOKIE_SECURE=1: cookie không bao giờ đi qua http trần.
COOKIE_SECURE = _env_bool("COOKIE_SECURE", default=False)

# ── OTP email (S19 T19-2, plan_sprint_19.md) ──
# FIXED_OTP_ACCOUNTS: env "email=code,email=code" → dict email(lower)->code cho account GHIM
# (tester/demo đi trọn flow OTP không phụ thuộc SMTP). Đọc qua module attr (`config.FIXED_OTP_
# ACCOUNTS`, monkeypatch được — app/auth/otp.py.issue() chỉ ĐỌC dict này, không tự parse).
#
# BOOT-TIME REFUSE (KHÔNG THƯƠNG LƯỢNG — bài học AIConnect, xem plan_sprint_19.md): mọi email
# trong FIXED_OTP_ACCOUNTS PHẢI đuôi `@example.test` (RFC-2606 — domain dành riêng cho test,
# KHÔNG thể là người thật). Sai 1 email → _parse_fixed_otp_accounts RAISE ngay — vì hàm này chạy
# Ở MODULE-LEVEL (dưới đây), bất kỳ import nào của app.config (main.py import gián tiếp qua hầu
# hết router) đều nổ NGAY LÚC IMPORT → uvicorn KHÔNG boot được. KHÔNG dùng warning (warning là
# đúng cái hố AIConnect: FIXED_OTP_EMAIL cũ không gate domain, bị set = Gmail thật của owner,
# server vẫn boot bình thường → thành backdoor thật). Default env RỖNG = TẮT, không account nào.
_FIXED_OTP_DOMAIN = "@example.test"


class FixedOtpConfigError(ValueError):
    """FIXED_OTP_ACCOUNTS env sai định dạng hoặc chứa email KHÔNG phải @example.test — raise lúc
    import module này (boot-time) → server KHÔNG lên. Message LUÔN chỉ rõ entry nào sai."""


def _parse_fixed_otp_accounts(raw: str) -> dict[str, str]:
    """ "email=code,email=code" → {email(lower,strip): code}. Rỗng/None → {} (tính năng TẮT).
    Raise FixedOtpConfigError nếu: thiếu '=', code rỗng, hoặc email không đuôi @example.test."""
    accounts: dict[str, str] = {}
    for raw_pair in (raw or "").split(","):
        pair = raw_pair.strip()
        if not pair:
            continue
        if "=" not in pair:
            raise FixedOtpConfigError(
                f"FIXED_OTP_ACCOUNTS entry sai định dạng (thiếu '='): '{pair}' — cần 'email=code'"
            )
        email_raw, _, code = pair.partition("=")
        email = email_raw.strip().lower()
        code = code.strip()
        if not email.endswith(_FIXED_OTP_DOMAIN):
            raise FixedOtpConfigError(
                f"FIXED_OTP_ACCOUNTS chứa email KHÔNG phải {_FIXED_OTP_DOMAIN}: '{email}' — account "
                f"ghim CHỈ được dùng domain test RFC-2606 (không thể là người thật). Sửa env này rồi "
                "khởi động lại — server sẽ KHÔNG boot cho tới khi hết email sai."
            )
        if not code:
            raise FixedOtpConfigError(f"FIXED_OTP_ACCOUNTS: email '{email}' thiếu code (dạng 'email=code')")
        accounts[email] = code
    return accounts


FIXED_OTP_ACCOUNTS: dict[str, str] = _parse_fixed_otp_accounts(os.environ.get("FIXED_OTP_ACCOUNTS", ""))

# OTP_LOG_FALLBACK (T19-2c, lệnh user 24/8 — ĐẢO một phần quyết fail-closed T19-1, CÓ PHANH):
# lab CHƯA có hạ tầng mail → cho phép email THẬT (không ghim) vẫn dùng OTP qua LOG SERVER tạm.
# Default OFF (an toàn). Ngay cả khi ON: SMTP CÓ cấu hình → fallback KHÔNG BAO GIỜ kích hoạt, mail
# LUÔN thắng (app/auth/otp.py._smtp_configured() — cùng điều kiện notify/email.py dùng để gửi thật)
# — cửa tạm tự chết ngay khi hạ tầng mail xuất hiện, không cần ai nhớ tắt tay. DEV-ONLY — KHÔNG bật
# ở deploy có SMTP thật (xem docs/deploy.md).
OTP_LOG_FALLBACK = _env_bool("OTP_LOG_FALLBACK", default=False)
