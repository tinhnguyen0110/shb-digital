"""FastAPI app entrypoint — S1 scaffold nền (T1-1) + orchestrator boot (T1-2).

Có: health + auth (login, JWT cookie, 2 account seed). Error envelope 4-field toàn hệ.
Startup: boot orchestrator (gán SDK runner cho seam + nối event sink) + dọn task mồ côi (§7).
Chat/SSE routes land in T1-3 (dùng orch.room.handle_room_event).
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.agent_surface import router as agent_surface_router
from app.api.approvals import router as approvals_router
from app.api.audit import router as audit_router
from app.api.audit_story import router as audit_story_router
from app.api.compare import router as compare_router
from app.api.conversations import router as conversations_router
from app.api.cost import router as cost_router
from app.api.form_intake import router as form_intake_router
from app.api.interrupt import router as interrupt_router
from app.api.models import router as models_router
from app.api.notifications import router as notifications_router
from app.api.ready import router as ready_router
from app.api.shadow_agreement import router as shadow_agreement_router
from app.api.sse import router as sse_router
from app.api.stats import router as stats_router
from app.auth.router import me_router
from app.auth.router import router as auth_router
from app.errors import register_error_handler

# T23-6 (khuôn D-100): boot-check cấu hình nguy hiểm — gọi Ở ĐÂY, mức module, TRƯỚC khi app/router
# dựng. Cấu hình bẩn ở `SHB_RUNTIME_MODE=bank` → raise ngay lúc import → uvicorn KHÔNG lên. Đặt
# trong lifespan là MUỘN (app đã dựng, cổng đã mở); warning thì vô dụng (xem docstring module).
# Mode mặc định `dev` → hàm này no-op, dev/CI chạy y như trước.
from app.runtime_security import enforce as _enforce_runtime_security

_enforce_runtime_security()

log = logging.getLogger("app")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # boot-cleanup (§7): task DB queued/running mồ côi từ đời trước → failed('server restart')
    # DEV_SKIP_AUTH cảnh báo (D-39): flag ON → mọi request = admin, không được dùng prod/demo thật
    from app.config import DEV_SKIP_AUTH
    from app.orch import main_session, registry, store

    if DEV_SKIP_AUTH:
        log.warning("⚠️  DEV_SKIP_AUTH ON — mọi request = admin, BỎ auth. KHÔNG dùng prod/demo thật.")

    registry.reset_all()
    try:
        # S6 (A): boot_time NGAY đầu startup → cleanup chỉ quét task ĐỜI TRƯỚC (queued_at < boot_time),
        # KHÔNG quét task đời-này. datetime.now(UTC) khớp queued_at (timestamptz).
        from datetime import UTC, datetime

        boot_time = datetime.now(UTC)
        n = await store.cleanup_orphans(boot_time)
        if n:
            log.info("boot-cleanup: %d task mồ côi (đời trước) → failed(server restart)", n)
    except Exception as e:  # noqa: BLE001 — DB chưa sẵn lúc boot không được chặn app lên
        log.warning("boot-cleanup skip (DB?): %s", e)
    main_session.boot()  # gán SDK runner cho seam + nối event sink (sub xong → wake main)
    yield


app = FastAPI(title="BANK Digital Expert Guild", lifespan=lifespan)

# T24-5 (SHB_EMBED_ORIGINS, sprints/plan_sprint_24.md §T24-5): CORS cho đường NHÚNG (FE T24-4
# widget cắm vào app ngoài). RỖNG (default) = KHÔNG gắn middleware — 0 đổi hành vi cho deploy
# chưa dùng embed (FE same-origin hiện tại không cần CORS, và không có preflight nào bị chặn thêm
# so với trước — thiếu middleware này chỉ LÀM SẬP embed, không phá đường cũ). allow_credentials=True
# (cookie auth D-56) → allow_origins PHẢI là allowlist tường minh, KHÔNG BAO GIỜ "*" — khoá cứng ở
# `app.runtime_security` cửa ④ (mode bank; dev/demo tự chịu trách nhiệm origin mình khai).
from app.config import EMBED_ORIGINS, cors_middleware_kwargs  # noqa: E402 — sau runtime_security enforce (cố ý)

_cors_kwargs = cors_middleware_kwargs(EMBED_ORIGINS)
if _cors_kwargs is not None:
    from fastapi.middleware.cors import CORSMiddleware

    app.add_middleware(CORSMiddleware, **_cors_kwargs)
    log.info("CORS embed bật cho %d origin (SHB_EMBED_ORIGINS)", len(EMBED_ORIGINS))

register_error_handler(app)  # ApiError + validation → body 4-field trần (CONTRACT §0)
app.include_router(auth_router)
app.include_router(me_router)  # /api/me (D-56 persona — Export FE T8-2)
app.include_router(conversations_router)  # conversations + chat (T1-3)
app.include_router(sse_router)  # SSE stream (T1-3)
app.include_router(approvals_router)  # approvals decide + list (T3-2)
app.include_router(models_router)  # providers/models cho FE dropdown (D-45b)
app.include_router(audit_router)  # tool_calls audit search (T4-1 §11)
app.include_router(interrupt_router)  # POST /interrupt huỷ sub (T4-3 §4.3)
app.include_router(compare_router)  # POST /compare single vs multi (T4-4 deliverable #5)
app.include_router(form_intake_router)  # POST /form-submit khách mới nộp hồ sơ (T9-1 D-57)
app.include_router(notifications_router)  # GET /notifications bell khách (T9-2 D-57)
app.include_router(stats_router)  # GET /stats + /assessments dashboard Control Tower (T13-1)
app.include_router(cost_router)  # GET /stats/cost + /stats/cost-trend (T16-2)
app.include_router(agent_surface_router)  # GET /api/agent-surface tờ khai quyền (T23-1a)
app.include_router(ready_router)  # GET /api/ready probe tổng hợp (T23-6, D-125)
app.include_router(audit_story_router)  # GET /api/audit/story/{key} audit kể chuyện (T23-8, D-127)
app.include_router(shadow_agreement_router)  # GET /api/stats/shadow-agreement sổ bóng (T24-3)


@app.get("/api/health")
def health() -> dict[str, bool]:
    return {"ok": True}
