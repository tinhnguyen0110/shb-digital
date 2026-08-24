"""Audit-story router (T23-8) — `GET /api/audit/story/{key}`: câu chuyện kiểm soát, admin, chỉ đọc.

Router MỎNG: mọi việc dựng chuyện ở `app.audit_story.build_story()` (xem docstring module đó cho
LUẬT KỂ + điểm trung thực). Prefix `/api/audit/story` nằm CẠNH `/api/audit` (T4-1) — cùng họ
"đọc sổ kiểm", cùng quyền admin, nhưng router riêng để không đụng vào endpoint đang chạy."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from app.audit_story import build_story
from app.auth.deps import require_admin
from app.errors import ApiError

router = APIRouter(prefix="/api/audit/story", tags=["audit"])


@router.get("/{key}")
async def get_audit_story(key: str, claims: dict = Depends(require_admin)) -> dict[str, Any]:
    """`key` = `application_id` (vd `APP08`) HOẶC `receipt_code` (vd `RC-2026-100004`).

    Không tra được → 404 envelope 4-field (SPEC §5). KHÔNG trả 200-với-truyện-rỗng: hồ sơ không
    tồn tại và hồ sơ tồn tại nhưng thiếu dấu vết là HAI chuyện khác nhau — cái sau vẫn 200 kèm
    `gaps` liệt kê chỗ trống."""
    try:
        story = build_story(key)
    except Exception as e:  # noqa: BLE001 — không để traceback/chi tiết DB ra bề mặt admin
        raise ApiError(
            500,
            "story_error",
            "Không dựng được câu chuyện kiểm soát cho mã này.",
            "Thử lại 1 lần; lặp lại thì kiểm log server.",
            retryable=True,
        ) from e
    if not story["found"]:
        raise ApiError(
            404,
            "not_found",
            f"Không tìm thấy hồ sơ hoặc biên nhận với mã '{key}'.",
            "Dùng mã hồ sơ (vd APP08) hoặc mã biên nhận (vd RC-2026-100004).",
            retryable=False,
        )
    return story
