"""Agent-surface router (T23-1a) — tờ khai quyền, chỉ-đọc. HAI endpoint, HAI cửa quyền:

- `GET /api/agent-surface`          — ADMIN. Bản đầy đủ (tool/bảng/cơ chế/proof_tests/counters).
- `GET /api/agent-surface/customer` — MỌI user đã đăng nhập (kể cả khách). Bản GỌN, allowlist.

Vì sao 2 endpoint chứ KHÔNG nới quyền 1 endpoint rồi lọc field (team-lead chốt 24/8): nới-rồi-lọc
thì mai kia thêm field mới là TỰ ĐỘNG rò sang cửa khách — mặc định thành "lộ". Allowlist dựng
field-by-field thì mặc định thành "kín". Bản khách sinh từ CÙNG nguồn `GUARANTEES` (không viết
tay lần hai) — xem `build_customer_surface()`.

Router MỎNG — mọi dẫn xuất ở `app.mount.agent_surface` (service layer). Router không business
logic (BE playbook §phân tầng)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from app.auth.deps import require_admin, require_user
from app.mount.agent_surface import build_agent_surface, build_customer_surface

router = APIRouter(prefix="/api/agent-surface", tags=["agent-surface"])


@router.get("")
async def get_agent_surface(claims: dict = Depends(require_admin)) -> dict[str, Any]:
    """Tờ khai quyền — 100% dẫn xuất từ code thật lúc gọi (không cache — bảng phải phản ánh CODE
    HIỆN TẠI, thêm tool mới là tờ khai tự hiện ngay request kế). Chi phí: quét AST REGISTRY 4 role
    (nhỏ, ~17 tool) — không đáng lo cho endpoint admin gọi không thường xuyên."""
    return build_agent_surface()


@router.get("/customer")
async def get_customer_surface(claims: dict = Depends(require_user)) -> dict[str, Any]:
    """Bản khai quyền GỌN cho KHÁCH — `require_user` (khách đã đăng nhập xem được; trước đây FE
    `CustomerGuarantees.tsx` gọi endpoint admin-only nên khách thật LUÔN 403, không bao giờ thấy
    lời hứa nào). KHÔNG dùng `require_admin`, cũng KHÔNG mở ẩn danh — lời hứa gắn với phiên của
    người dùng, không phải trang public.

    Payload: allowlist tường minh 3 khoá, 0 thuật ngữ nội bộ — xem `build_customer_surface()`."""
    return build_customer_surface()
