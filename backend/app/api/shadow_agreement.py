"""Shadow-agreement router (T24-3) — `GET /api/stats/shadow-agreement`: máy đề xuất vs người quyết.

Router MỎNG: mọi phép đếm ở `app.orch.shadow_reviews.agreement_stats()` (xem docstring module đó
cho 3 luật, đặc biệt LUẬT 2 về mẫu số). Prefix nằm CẠNH `/api/stats` (T13-1) — cùng họ "số cho
Control Tower", cùng quyền admin, nhưng router riêng để không đụng endpoint đang chạy.

Endpoint LUÔN 200 kể cả khi chưa migrate/đọc sổ lỗi — `available: false` + số 0, KHÔNG 500:
trang admin mất một ô số thì vẫn dùng được, còn 500 thì hỏng cả trang. Phân biệt "chưa đo được"
(`agreement_rate: null`) với "đo được và bằng 0" là việc của `agreement_stats`, không phải router.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from app.auth.deps import require_admin
from app.orch.shadow_reviews import agreement_stats

router = APIRouter(prefix="/api/stats", tags=["stats"])


@router.get("/shadow-agreement")
async def get_shadow_agreement(claims: dict = Depends(require_admin)) -> dict[str, Any]:
    """% trùng máy↔người, KÈM mẫu số và mọi rổ bị loại.

    Đọc `agreement_rate` mà bỏ `comparable_rows` là đọc sai: rate tính trên đúng tập dòng máy CÓ
    ý kiến và đã có người quyết; `excluded` nói rõ phần còn lại rơi đâu."""
    import asyncio

    return await asyncio.to_thread(agreement_stats)
