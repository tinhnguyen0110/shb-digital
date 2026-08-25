"""events.py (T29-2) — ghi sự kiện VÀO/RA hệ vào `auth_events`. BEST-EFFORT.

Xem migration `c9e2a5f83b71` cho lý do thiết kế đầy đủ. Hai luật sống còn của file này:

**1. KHÔNG BAO GIỜ chặn đường auth.** Ghi vết hỏng → log rồi thôi. Login là **cửa vào toàn hệ**;
chặn nó vì một cuốn sổ PHỤ hỏng là tự bắn vào chân — mất luôn khả năng vào sửa chính cái sổ đang
hỏng. Ngược hướng fail với vết knob (D-159) và vết xoá ca (T29-1), **cố ý**: hai cái kia là nút
tiền / hành động huỷ dữ liệu, còn đây là cánh cửa.

**2. CHỈ GHI SỰ KIỆN, KHÔNG GHI BÍ MẬT.** Không OTP, không token, không hash, không mật khẩu,
không cookie. Chỉ: *ai · sự kiện gì · lúc nào · qua đường nào*. Ai thêm field vào đây phải tự hỏi
"nếu bảng này rò ra ngoài thì mất gì" — hôm nay câu trả lời là "gần như không gì", và nên giữ vậy.
"""

from __future__ import annotations

import logging

import psycopg2

from app.db.config import DATABASE_URL

log = logging.getLogger("auth.events")

EVENT_LOGIN = "login"
EVENT_LOGOUT = "logout"

# Tên ĐƯỜNG auth, không phải IP/user-agent (chưa có nhu cầu đo, và thêm dữ liệu cá nhân vào sổ khi
# chưa cần là đi ngược đúng thứ chuông cửa T26-1 đã cẩn thận tránh).
SOURCE_PASSWORD = "password"
SOURCE_OTP = "otp"
SOURCE_GOOGLE = "google"
SOURCE_LOGOUT = "logout"


def record(event: str, source: str, user_id: str | None) -> None:
    """Ghi 1 dòng vết. **KHÔNG BAO GIỜ raise** — mọi lỗi nuốt + log (LUẬT 1).

    `user_id=None` hợp lệ: logout khi không có phiên nhận diện được. Ghi NULL vẫn hơn bỏ dòng —
    "có người bấm thoát lúc này" tự nó là dữ kiện."""
    conn = None
    try:
        conn = psycopg2.connect(DATABASE_URL, connect_timeout=2)
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO auth_events(user_id, event, source) VALUES (%s, %s, %s)",
                (user_id, event, source),
            )
    except Exception:  # noqa: BLE001 — LUẬT 1: sổ vết KHÔNG được chặn cửa vào hệ
        log.warning("auth_events: ghi vết %s/%s thất bại — đường auth KHÔNG bị ảnh hưởng", event, source)
        log.debug("auth_events: chi tiết lỗi ghi vết", exc_info=True)
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:  # noqa: BLE001 — kể cả close hỏng cũng không được nổi lên
                pass
