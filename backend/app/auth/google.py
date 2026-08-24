"""Google OAuth — tầng service: gọi Google (đổi code → token → userinfo) + upsert user KHÁCH.

Port pattern Authorization-Code flow đã chạy prod (QA Runner) → style shb: httpx SYNC (router shb
là def thường), psycopg2 (nhất quán auth/service.py), lỗi ném GoogleOAuthError để router dịch ra
ApiError envelope 4-field. KHÔNG biết HTTP request/response của app (router lo), KHÔNG biết JWT
(security.py lo). Test monkeypatch 2 hàm exchange_code/fetch_userinfo — không cần mạng Google.
"""

from __future__ import annotations

from typing import Any

import httpx
import psycopg2
import psycopg2.errors
import psycopg2.extras

from app import config
from app.db.config import DATABASE_URL

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://www.googleapis.com/oauth2/v3/userinfo"


class GoogleOAuthError(Exception):
    """Google trả lỗi / thiếu field khi đổi code hoặc lấy userinfo — router dịch ra 502."""


class GoogleEmailConflict(Exception):
    """Google userinfo trả email TRÙNG 1 account đã tồn tại (OTP T19-2 / password, chưa gắn
    google_sub) nhưng KHÔNG email_verified — 'sai thì tách' (bài học AIConnect, plan_sprint_19.md):
    KHÔNG tự gộp 2 danh tính chưa cùng chứng minh 1 người. Router dịch ra lỗi sạch, KHÔNG 500."""


def is_configured() -> bool:
    """Đủ env chưa: bật cờ + có client_id/secret. redirect_uri có default localhost."""
    return bool(config.AUTH_GOOGLE_ENABLED and config.GOOGLE_OAUTH_CLIENT_ID and config.GOOGLE_OAUTH_CLIENT_SECRET)


def exchange_code(code: str) -> str:
    """Đổi authorization code → access_token (server-side, mang client_secret — FE không thấy)."""
    with httpx.Client(timeout=15.0) as client:
        resp = client.post(
            GOOGLE_TOKEN_URL,
            data={
                "code": code,
                "client_id": config.GOOGLE_OAUTH_CLIENT_ID,
                "client_secret": config.GOOGLE_OAUTH_CLIENT_SECRET,
                "redirect_uri": config.GOOGLE_OAUTH_REDIRECT_URI,
                "grant_type": "authorization_code",
            },
        )
    if resp.status_code != 200:
        raise GoogleOAuthError(f"token exchange failed: {resp.text[:200]}")
    access = resp.json().get("access_token")
    if not access:
        raise GoogleOAuthError("Google không trả access_token")
    return access


def fetch_userinfo(access_token: str) -> dict[str, Any]:
    """Lấy {sub, email, email_verified, name, ...} — email_verified thiếu (endpoint cũ/lạ) coi
    như False (fail-closed — mất field thà KHÔNG tự gộp còn hơn gộp nhầm, xem upsert_google_user)."""
    with httpx.Client(timeout=15.0) as client:
        resp = client.get(GOOGLE_USERINFO_URL, headers={"Authorization": f"Bearer {access_token}"})
    if resp.status_code != 200:
        raise GoogleOAuthError(f"userinfo fetch failed: {resp.text[:200]}")
    info = resp.json()
    if not info.get("sub") or not info.get("email"):
        raise GoogleOAuthError("userinfo thiếu sub/email")
    return info


def _link_if_existing(
    cur: Any, conn: Any, email_norm: str, google_sub: str, email_verified: bool
) -> dict[str, Any] | None:
    """Helper nội bộ upsert_google_user: nếu ĐÃ có user username=email_norm mà google_sub CÒN
    NULL (tạo bởi OTP T19-2 hoặc password register — 'chiều vỡ' phát hiện lúc review T19-2):
      - email_verified=True  → LINK (UPDATE google_sub, điều kiện kép chống race) — người chứng
        minh sở hữu inbox qua Google-verified = cùng người đã chứng minh qua OTP/password.
      - email_verified=False → raise GoogleEmailConflict (sai-thì-tách, KHÔNG link mù).
    Trả None nếu KHÔNG có row nào như vậy — caller (upsert_google_user) đi tiếp nhánh tạo mới."""
    cur.execute("SELECT id, username, role, google_sub FROM users WHERE username=%s", (email_norm,))
    existing = cur.fetchone()
    if not existing or existing["google_sub"] is not None:
        return None
    if not email_verified:
        raise GoogleEmailConflict(
            f"email {email_norm} đã có account (OTP/password) nhưng Google chưa xác minh email "
            "này — KHÔNG tự gộp (sai-thì-tách, plan_sprint_19.md)."
        )
    cur.execute("UPDATE users SET google_sub=%s WHERE id=%s AND google_sub IS NULL", (google_sub, existing["id"]))
    conn.commit()
    cur.execute("SELECT id, username, role FROM users WHERE id=%s", (existing["id"],))
    return dict(cur.fetchone())


def _insert_new_google_user(cur: Any, email_norm: str, google_sub: str) -> None:
    """INSERT KHÁCH MỚI role='customer' — tách hàm riêng để test dễ giả lập race (UniqueViolation)
    tại đúng điểm này mà không phải mock nguyên cursor."""
    cur.execute(
        "INSERT INTO users (username, pass_hash, role, owner_id, email, google_sub) "
        "VALUES (%s, NULL, 'customer', NULL, %s, %s) ON CONFLICT (google_sub) DO NOTHING",
        (email_norm, email_norm, google_sub),
    )


def upsert_google_user(*, google_sub: str, email: str, email_verified: bool = False) -> dict[str, Any]:
    """Tìm user theo google_sub; chưa có → tìm theo username=email_norm (account OTP T19-2/password
    CÙNG email đã tồn tại, chưa gắn Google — xem `_link_if_existing`); vẫn không có → tạo KHÁCH MỚI
    role='customer' (D-56).

    - username = email (unique users.username giữ nguyên bất biến).
    - pass_hash NULL (không có mật khẩu — login password với user này fail 401 bình thường).
    - owner_id NULL = khách mới CHƯA có hồ sơ nghiệp vụ — form intake (D-57 S9) sẽ gắn sau.
    Idempotent: gọi lại cùng sub → trả đúng row cũ. Race INSERT (2 callback Google song song, HOẶC
    OTP/password vừa tạo username=email_norm GIỮA lúc ta check và INSERT) → bắt UniqueViolation,
    rollback, re-check theo google_sub rồi theo username — không còn đường nào rơi ra 500.
    Trả {id, username, role}.
    """
    email_norm = email.lower().strip()
    conn = psycopg2.connect(DATABASE_URL)
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SELECT id, username, role FROM users WHERE google_sub=%s", (google_sub,))
            row = cur.fetchone()
            if row:
                return dict(row)

            linked = _link_if_existing(cur, conn, email_norm, google_sub, email_verified)
            if linked is not None:
                return linked

            try:
                _insert_new_google_user(cur, email_norm, google_sub)
                conn.commit()
            except psycopg2.errors.UniqueViolation:
                conn.rollback()
                cur.execute("SELECT id, username, role FROM users WHERE google_sub=%s", (google_sub,))
                row = cur.fetchone()
                if row:
                    return dict(row)
                linked = _link_if_existing(cur, conn, email_norm, google_sub, email_verified)
                if linked is not None:
                    return linked
                raise
            cur.execute("SELECT id, username, role FROM users WHERE google_sub=%s", (google_sub,))
            return dict(cur.fetchone())
    finally:
        conn.close()
