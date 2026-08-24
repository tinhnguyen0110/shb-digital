"""doorbell.py (T26-1) — CHUÔNG CỬA: báo hệ NGOÀI rằng có phiếu chờ duyệt.

Luận điểm phục vụ (sếp chốt): *"ngân hàng không phải đổi gì"*. Không xây workbench RM — chỉ REO
lên ở hệ họ đang dùng, rồi người bấm link quay về Tower duyệt.

═══ 3 LUẬT (đọc trước khi sửa) ═══

**1. CHUÔNG, KHÔNG PHẢI ỐNG DẪN.** Đây là thông báo MỘT CHIỀU, read-only. **KHÔNG có endpoint
nhận-quyết-định-từ-ngoài**, không webhook ngược, không token duyệt-qua-link. Người nhận chuông
bấm `tower_url`, ĐĂNG NHẬP, rồi duyệt qua ĐÚNG đường `POST /api/approvals/{id}/decide` hiện có —
authz nguyên vẹn, phanh nguyên vẹn, vết kiểm toán nguyên vẹn. Thêm một đường quyết định thứ hai
là phá đúng thứ cả hệ này dựng ra để bảo vệ. Ai định "cho duyệt luôn từ Slack cho tiện" thì đọc
lại dòng này trước.

**2. PAYLOAD VÔ HẠI — ĐÚNG 5 FIELD, KHÔNG PII.** `approval_id · action · status · created_at ·
tower_url`. **KHÔNG số tiền, KHÔNG tên khách, KHÔNG loan_id/application_id, KHÔNG nội dung chat.**
Chuông báo **CÓ VIỆC**, không kể **việc gì** — vì đầu bên kia là hệ NGOÀI hạ tầng ngân hàng, và
mọi thứ gửi ra đó là thứ mình không còn kiểm soát được nữa. Ai cần biết chi tiết thì mở Tower,
nơi có authz. Khoá máy: `test_payload_has_exactly_five_harmless_fields` + scanner PII.

**3. GHI NGOÀI TX, KHÔNG BAO GIỜ CHẶN PHIẾU.** Cùng luật sổ bóng (D-135): chuông là QUAN SÁT.
Receiver chết/chậm/trả 500 → phiếu vẫn sinh nguyên vẹn, lượt vẫn chạy tiếp. 2 lớp chắn
(`except` trong này + `except` ở hook gọi), timeout NGẮN 2s, retry đúng 1 lần rồi thôi. Không
hàng đợi, không outbox — SPEC §14 cấm, và một cái chuông cần retry bền thì nó đã là ống dẫn.
"""

from __future__ import annotations

import json
import logging
import os
import urllib.error
import urllib.request
from datetime import UTC, datetime
from typing import Any

import psycopg2

from app.db.config import DATABASE_URL

log = logging.getLogger("orch.doorbell")

_URL_ENV = "SHB_DOORBELL_URL"
_TIMEOUT_S = 2.0
_ATTEMPTS = 2  # lần đầu + ĐÚNG 1 retry (LUẬT 3)

# 5 field vô hại — khoá cứng để ai thêm field mới phải sửa ở đây và đụng test PII.
PAYLOAD_FIELDS = ("approval_id", "action", "status", "created_at", "tower_url")


def doorbell_url() -> str:
    """`SHB_DOORBELL_URL` — RỖNG/không set = **TẮT HẲN** (0 đổi hành vi mặc định, cùng khuôn
    `SHB_EMBED_ORIGINS`). Đọc env MỖI LẦN, không cache: bật/tắt chuông không cần restart."""
    return (os.environ.get(_URL_ENV) or "").strip()


def _tower_url(approval_id: str) -> str:
    """Link NGƯỜI bấm để về Tower duyệt. Dùng CHÍNH `notify.hooks.app_url()` — một nguồn duy nhất
    cho "app ở đâu", không tự chế biến thể thứ hai rồi lệch nhau khi đổi domain."""
    from app.notify.hooks import app_url

    return f"{app_url().rstrip('/')}/tower/approvals/{approval_id}"


def _approval_facts(approval_id: str) -> tuple[str, str]:
    """(status, created_at ISO) đọc từ DB. Lỗi/không thấy → `("pending", now)`.

    Fallback an toàn vì hook này CHỈ chạy ở nhánh vừa sinh phiếu pending — `status='pending'` đúng
    theo cấu trúc, và `created_at≈now` vì chuông reo ngay sau commit. Không để thiếu field (LUẬT 2
    đòi đủ 5) và cũng không bịa thứ gì có ý nghĩa nghiệp vụ."""
    try:
        conn = psycopg2.connect(DATABASE_URL, connect_timeout=2)
    except psycopg2.Error:
        log.warning("doorbell: không đọc được phiếu %s (DB) — dùng mốc thời gian hiện tại", approval_id)
        return "pending", datetime.now(UTC).isoformat(timespec="seconds")
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT status, created_at FROM approvals WHERE id::text=%s", (approval_id,))
            row = cur.fetchone()
        if not row:
            return "pending", datetime.now(UTC).isoformat(timespec="seconds")
        status, created = row
        created_iso = created.isoformat() if hasattr(created, "isoformat") else str(created)
        return str(status), created_iso
    except psycopg2.Error:
        return "pending", datetime.now(UTC).isoformat(timespec="seconds")
    finally:
        conn.close()


def build_payload(approval_id: str, action: str) -> dict[str, Any]:
    """ĐÚNG 5 field vô hại (LUẬT 2). Tách khỏi việc gửi để test được không cần mạng."""
    status, created_at = _approval_facts(approval_id)
    return {
        "approval_id": str(approval_id),
        "action": str(action),
        "status": status,
        "created_at": created_at,
        "tower_url": _tower_url(approval_id),
    }


def _post_once(url: str, body: bytes) -> int:
    req = urllib.request.Request(  # noqa: S310 — URL do NGƯỜI VẬN HÀNH khai qua env, không phải input người dùng
        url, data=body, headers={"Content-Type": "application/json"}, method="POST"
    )
    with urllib.request.urlopen(req, timeout=_TIMEOUT_S) as resp:  # noqa: S310 — như trên
        return int(getattr(resp, "status", 0) or 0)


def ring(approval_id: str, action: str) -> bool:
    """Reo chuông. `True` = receiver nhận; `False` = tắt/hỏng (đã log). **KHÔNG BAO GIỜ raise.**

    Hỏng thì THÔI, không xếp hàng đợi gửi lại sau: SPEC §14 cấm outbox/replay, và một cái chuông
    cần cơ chế giao-hàng-bền thì nó đã thành ống dẫn — lúc đó hệ ngoài bắt đầu TIN vào việc mình
    luôn nhận được chuông, mà đó là lời hứa ta không giữ nổi. Phiếu vẫn nằm trong Tower; Tower mới
    là nguồn sự thật, chuông chỉ là lời nhắc."""
    url = doorbell_url()
    if not url:
        return False  # TẮT — đường mặc định, im lặng có chủ đích
    try:
        body = json.dumps(build_payload(approval_id, action), ensure_ascii=False).encode()
    except Exception:  # noqa: BLE001 — dựng payload hỏng KHÔNG được nổi lên đường duyệt
        log.warning("doorbell: dựng payload lỗi cho phiếu %s", approval_id, exc_info=True)
        return False

    for attempt in range(1, _ATTEMPTS + 1):
        try:
            status = _post_once(url, body)
            if 200 <= status < 300:
                return True
            log.warning("doorbell: receiver trả %s (lần %d/%d) — phiếu %s", status, attempt, _ATTEMPTS, approval_id)
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            log.warning("doorbell: gọi receiver lỗi (lần %d/%d) — phiếu %s: %s", attempt, _ATTEMPTS, approval_id, e)
        except Exception:  # noqa: BLE001 — cửa cuối: không gì từ đây được chặn phiếu
            log.warning(
                "doorbell: lỗi lạ khi reo (lần %d/%d) — phiếu %s", attempt, _ATTEMPTS, approval_id, exc_info=True
            )
    log.warning("doorbell: KHÔNG reo được cho phiếu %s — phiếu vẫn nằm trong Tower, không mất việc", approval_id)
    return False
