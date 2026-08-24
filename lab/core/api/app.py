"""Student runtime server :8960 — the SHARED control gate for every mission.

L2 refactor (12/7): app.py = thin ASSEMBLY. State/helpers → api/deps.py. Routes → api/routers/*
(sessions/comments/templates/tracing/feedback/grading/teacher/missions). app.py only keeps
/,/ui,/health (touch app/UI directly) + include_router + __main__. Every endpoint's route path +
response shape UNCHANGED vs the 1-file version (FE depends on it) — proven by an empty route-table diff.

Run:  cd battle/core && PORT=8960 python3 -m api.app
      (MISSIONS_DIR defaults anchored on __file__ → battle/missions; override via env if needed)
SDK auth: Claude CLI (subscription) — no API key needed.
"""
from __future__ import annotations

import asyncio
import os
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from fastapi.responses import FileResponse, RedirectResponse

from api.deps import MISSIONS_DIR, UI_FILE, _close_and_pop, _reap_idle_sessions, _sessions
from api.routers import (comments, feedback, grading, missions, sessions, teacher,
                         templates, tracing)
from api.routers.missions import list_missions


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # idle-TTL reaper (BE-1 12/7): background task closing sessions quiet past the TTL → kills the
    # claude CLI subprocess, blocks the leak-to-OOM. Runs the whole process life; cancelled cleanly at shutdown.
    reaper = asyncio.create_task(_reap_idle_sessions())
    try:
        yield
    finally:
        reaper.cancel()
        try:
            await reaper
        except asyncio.CancelledError:
            pass
        # cleanly close every still-live session: close + pop any leftover client so no subprocess
        # is left behind at process shutdown. close() is idempotent.
        for sid in list(_sessions):
            await _close_and_pop(sid)


app = FastAPI(lifespan=lifespan)
for _r in (sessions, comments, templates, tracing, feedback, grading, teacher, missions):
    app.include_router(_r.router)


@app.get("/health")
async def health():
    checks = {}
    for m in (await list_missions())["missions"]:
        try:
            async with httpx.AsyncClient() as c:
                r = await c.get(f"{m['tool_server']}/health", timeout=3)
            checks[m["mission"]] = {"tool_server": "ok" if r.status_code == 200 else f"HTTP {r.status_code}"}
        except Exception as e:
            checks[m["mission"]] = {"tool_server": f"down: {e.__class__.__name__}"}
    return {"ok": True, "missions_dir": str(MISSIONS_DIR),
            "live_sessions": list(_sessions), "tool_servers": checks}


@app.get("/")
async def root():
    return RedirectResponse("/ui")


@app.get("/ui")
async def ui():
    return FileResponse(UI_FILE)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", "8960")))
