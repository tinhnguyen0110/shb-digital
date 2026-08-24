"""OTP email — service core (S19 T19-1). Bảng `otp_challenges`, issue()/verify() thuần —
KHÔNG biết HTTP (router T19-2 lo dịch exception → error 4-field), KHÔNG biết FIXED_OTP_ACCOUNTS
parsing/boot-refuse (T19-2 lo, service này chỉ ĐỌC `config.FIXED_OTP_ACCOUNTS` như 1 điểm nối).

Bài học mượn có trả giá từ AIConnect (plan_sprint_19.md): code_hash SHA-256 (KHÔNG plaintext) ·
TTL 10' · attempt-cap 5 lần LƯU DB (sống qua restart) · MỌI nhánh verify-fail collapse về MỘT
kết quả (bool False), enforce TẠI service (chống account-enumeration qua timing/shape) · so hash
bằng secrets.compare_digest · rate-limit request+verify in-process (1 worker, dict+timestamp,
không Redis SPEC §14) · KHÔNG BAO GIỜ log plaintext code.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import logging
import secrets
import time
from typing import Any

import psycopg2
import psycopg2.extras

from app import config
from app.db.config import DATABASE_URL

log = logging.getLogger("auth.otp")

_TTL_MINUTES = 10
_MAX_ATTEMPTS = 5  # verify sai LƯU DB, sống qua restart (khác rate-limit in-process dưới đây)

# Rate-limit in-process (1 worker — khớp N4, SPEC §14 cấm Redis): dict + list[timestamp monotonic].
# Reset khi restart process — chấp nhận được cho demo-grade (khác attempt-cap DB, cố ý bền hơn).
_RATE_WINDOW_S = 15 * 60
_MAX_ISSUE_PER_WINDOW = 5
_MAX_VERIFY_PER_WINDOW = 10
_issue_log: dict[str, list[float]] = {}
_verify_log: dict[str, list[float]] = {}


class OtpRateLimited(Exception):
    """Quá số lần issue/verify cho phép trong cửa sổ 15 phút — router (T19-2) map 429."""


class OtpChannelUnavailable(Exception):
    """Không gửi được OTP qua mail (thiếu SMTP hoặc gửi lỗi giữa chừng) cho email KHÔNG nằm
    trong FIXED_OTP_ACCOUNTS — router (T19-2) map code=otp_channel_unavailable."""


def _consume_rate(log_: dict[str, list[float]], key: str, limit: int, now: float) -> bool:
    """True + ghi nhận lần này nếu còn dưới ngưỡng trong cửa sổ _RATE_WINDOW_S; False (không ghi
    thêm) nếu đã chạm limit. Prune mốc cũ ngoài cửa sổ mỗi lần gọi (dict không phình vô hạn)."""
    window_start = now - _RATE_WINDOW_S
    hits = [t for t in log_.get(key, []) if t >= window_start]
    if len(hits) >= limit:
        log_[key] = hits
        return False
    hits.append(now)
    log_[key] = hits
    return True


def reset_rate_limits() -> None:
    """Xoá sạch bộ đếm rate-limit in-process — CHỈ cho test (hermetic giữa các case), KHÔNG gọi
    trong flow sản phẩm."""
    _issue_log.clear()
    _verify_log.clear()


def _gen_code() -> str:
    """6 số ngẫu nhiên CSPRNG, zero-pad ('000000' hợp lệ)."""
    return f"{secrets.randbelow(10**6):06d}"


def _hash_code(code: str) -> str:
    return hashlib.sha256(code.encode("utf-8")).hexdigest()


def _send_otp_mail(email: str, code: str) -> bool:
    """Gửi OTP qua transport T9-2 (notify/email.py) — KHÔNG mọc đường mail thứ hai. Trả True/False
    y hệt send_email (no-op thiếu SMTP hoặc lỗi giữa chừng đều False — fail-closed ở caller).

    Import CỤC BỘ (không top-level) — cùng pattern notify/hooks.py: test monkeypatch
    `app.notify.email.send_email` phải có hiệu lực (import ở module-scope sẽ bind cứng tham
    chiếu cũ, monkeypatch source module không xuyên qua được)."""
    from app.notify.email import send_email

    subject = "Mã xác thực đăng nhập — BANK Digital"
    body = (
        f"Mã xác thực (OTP) của bạn là: {code}\n\n"
        f"Mã có hiệu lực trong {_TTL_MINUTES} phút, dùng một lần duy nhất.\n"
        "Nếu bạn không yêu cầu mã này, vui lòng bỏ qua email này."
    )
    return send_email(email, subject, body)


def _smtp_configured() -> bool:
    """Cùng điều kiện notify/email.py._smtp_env() dùng để quyết THẬT có gửi mail được không — CỐ
    Ý không chế điều kiện thứ hai (T19-2c: SMTP có cấu hình → log-fallback KHÔNG BAO GIỜ kích
    hoạt, kể cả flag ON — đọc trực tiếp os.environ như email.py, không cache/import lệch nhau)."""
    import os

    return bool(os.environ.get("SMTP_USER")) and bool(os.environ.get("SMTP_APP_PASSWORD"))


def issue(email: str) -> str:
    """Phát 1 OTP cho email — trả CODE PLAINTEXT (chỉ để test/nội bộ đọc; router T19-2 KHÔNG BAO
    GIỜ đưa giá trị này vào response HTTP).

    - email trong FIXED_OTP_ACCOUNTS → dùng code ghim, KHÔNG gửi mail (miễn nhiễm SMTP) — mọi thứ
      khác (hash/TTL/single-use/invalidate-cũ) giữ NGUYÊN, không phải nhánh bypass verify.
    - Ngược lại, SMTP CÓ cấu hình → PHẢI gửi mail được mới ghi DB (fail-closed): gửi lỗi → raise
      OtpChannelUnavailable, KHÔNG tạo challenge (không có ai giữ code để verify).
    - Ngược lại, SMTP KHÔNG cấu hình + `config.OTP_LOG_FALLBACK` ON (T19-2c, lệnh user — cửa tạm
      lúc lab chưa có hạ tầng mail, CÓ PHANH) → GHI LOG `[DEV-OTP] <email> code=<code>` mức WARNING
      thay vì gửi mail, vẫn đi TRỌN pipeline (hash/TTL/single-use) như đường mail thật.
    - Ngược lại (SMTP KHÔNG cấu hình + flag OFF, mặc định) → OtpChannelUnavailable y T19-1.
    - Quá _MAX_ISSUE_PER_WINDOW lần / email / 15' → raise OtpRateLimited (check TRƯỚC khi sinh code
      hay chạm DB/mail — chặn sớm).
    """
    email_norm = email.strip().lower()
    now_mono = time.monotonic()
    if not _consume_rate(_issue_log, email_norm, _MAX_ISSUE_PER_WINDOW, now_mono):
        raise OtpRateLimited(f"quá {_MAX_ISSUE_PER_WINDOW} lần yêu cầu OTP / 15 phút cho {email_norm}")

    fixed_code = config.FIXED_OTP_ACCOUNTS.get(email_norm)
    if fixed_code is not None:
        code = fixed_code
    elif config.OTP_LOG_FALLBACK and not _smtp_configured():
        # T19-2c — SMTP CÓ cấu hình luôn thắng nhánh này dù flag ON (điều kiện `not _smtp_configured()`
        # kiểm NGAY LÚC GỌI, không cache) → cửa tạm tự chết khi hạ tầng mail thật xuất hiện.
        code = _gen_code()
        log.warning("[DEV-OTP] %s code=%s", email_norm, code)
    else:
        code = _gen_code()
        if not _send_otp_mail(email_norm, code):
            raise OtpChannelUnavailable(f"không gửi được OTP tới {email_norm}")

    code_hash = _hash_code(code)
    expires_at = dt.datetime.now(dt.UTC) + dt.timedelta(minutes=_TTL_MINUTES)
    conn = psycopg2.connect(DATABASE_URL)
    try:
        with conn.cursor() as cur:
            # 1 challenge sống/email — vô hiệu challenge cũ CHƯA dùng (used_at NULL) của cùng email.
            cur.execute("UPDATE otp_challenges SET used_at = now() WHERE email=%s AND used_at IS NULL", (email_norm,))
            cur.execute(
                "INSERT INTO otp_challenges (email, code_hash, expires_at) VALUES (%s, %s, %s)",
                (email_norm, code_hash, expires_at),
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    log.info("OTP issued cho %s", email_norm)  # KHÔNG BAO GIỜ log code
    return code


def verify(email: str, code: str) -> bool:
    """Xác minh code cho email. True = đúng (challenge đóng, single-use). False = MỌI nhánh khác
    (không có challenge / hết hạn / đã dùng / khoá do sai ≥5 lần / hash lệch / rate-limited) —
    cố ý KHÔNG phân biệt lý do ra ngoài (chống account-enumeration/oracle timing)."""
    email_norm = email.strip().lower()
    now_mono = time.monotonic()
    if not _consume_rate(_verify_log, email_norm, _MAX_VERIFY_PER_WINDOW, now_mono):
        return False

    conn = psycopg2.connect(DATABASE_URL)
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            # created_at là timestamp GIAO DỊCH (now() lúc transaction bắt đầu) — nhiều INSERT
            # trong cùng transaction/millisecond có thể trùng giá trị; ", id DESC" tie-break để
            # "challenge mới nhất" xác định, không phụ thuộc thứ tự trả về không đảm bảo của PG.
            cur.execute(
                "SELECT id, code_hash, attempts, expires_at, used_at FROM otp_challenges "
                "WHERE email=%s ORDER BY created_at DESC, id DESC LIMIT 1 FOR UPDATE",
                (email_norm,),
            )
            row: dict[str, Any] | None = cur.fetchone()
            if row is None:
                conn.commit()
                return False
            now = dt.datetime.now(dt.UTC)
            valid_window = row["used_at"] is None and row["expires_at"] > now and row["attempts"] < _MAX_ATTEMPTS
            if not valid_window:
                conn.commit()
                return False
            match = secrets.compare_digest(_hash_code(code), row["code_hash"])
            if match:
                cur.execute("UPDATE otp_challenges SET used_at = now() WHERE id=%s", (row["id"],))
                conn.commit()
                return True
            cur.execute("UPDATE otp_challenges SET attempts = attempts + 1 WHERE id=%s", (row["id"],))
            conn.commit()
            return False
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def upsert_otp_user(email: str) -> dict[str, Any]:
    """Tìm user theo username=email; chưa có → tạo KHÁCH MỚI role='customer' (S19 T19-2, CÙNG
    KHUÔN app/auth/google.py.upsert_google_user — chỉ khác khoá định danh: Google dùng google_sub,
    OTP không có ID ngoài nào khác email nên dùng thẳng username=email, đã unique sẵn).

    - pass_hash NULL (không mật khẩu — login password với account này fail 401 bình thường, y hệt
      account Google-only).
    - owner_id NULL = khách mới CHƯA có hồ sơ nghiệp vụ — form intake (D-57) gắn sau.
    - Idempotent: gọi lại cùng email → trả đúng row cũ. Race 2 verify song song cùng email →
      ON CONFLICT (username) DO NOTHING rồi SELECT lại (không 500, không duplicate).
    CHỈ gọi SAU KHI verify() đã trả True — hàm này KHÔNG tự kiểm code, router (T19-2) chịu trách
    nhiệm thứ tự gọi."""
    email_norm = email.strip().lower()
    conn = psycopg2.connect(DATABASE_URL)
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SELECT id, username, role FROM users WHERE username=%s", (email_norm,))
            row = cur.fetchone()
            if row:
                return dict(row)
            cur.execute(
                "INSERT INTO users (username, pass_hash, role, owner_id, email) "
                "VALUES (%s, NULL, 'customer', NULL, %s) ON CONFLICT (username) DO NOTHING",
                (email_norm, email_norm),
            )
            conn.commit()
            cur.execute("SELECT id, username, role FROM users WHERE username=%s", (email_norm,))
            return dict(cur.fetchone())
    finally:
        conn.close()
