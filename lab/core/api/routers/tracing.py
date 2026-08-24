"""Router tracing cho process — answer/tools/transcript/verify + stats/frictions/tools
(L2 refactor 12/7 — split from api/app.py). Path + response shape UNCHANGED."""
from __future__ import annotations

import httpx
from fastapi import APIRouter
from fastapi.responses import PlainTextResponse

from api.deps import MISSIONS_DIR, _find_trace, _trace_for
from config import load_mission_cfg
from grading.verify import verify_session

router = APIRouter()


# ---------- API tracing cho process ----------

@router.get("/sessions/{sid}/answer")
async def session_answer(sid: str):
    t = _find_trace(sid)
    return t.answer(sid) if t else {"error": "KHÔNG_THẤY"}


@router.get("/sessions/{sid}/tools")
async def session_tools(sid: str):
    t = _find_trace(sid)
    return {"session_id": sid, "tool_calls": t.tool_calls(sid)} if t else {"error": "KHÔNG_THẤY"}


@router.get("/sessions/{sid}/transcript")
async def session_transcript(sid: str):
    t = _find_trace(sid)
    return PlainTextResponse(t.transcript_md(sid) if t else f"(không có session {sid})")


@router.get("/sessions/{sid}/verify")
async def session_verify(sid: str):
    """NUMBER-CROSS-CHECK tier-1 (C3): every number/ID/name in the answer ↔ a source in tool result / input.
    No source = RED — for a HUMAN to review, not auto-fail."""
    t = _find_trace(sid)
    if not t:
        return {"error": "KHÔNG_THẤY"}
    row = t.conn.execute("SELECT mission FROM sessions WHERE id=?", [sid]).fetchone()
    static_ctx = ""
    try:
        cfg = load_mission_cfg(MISSIONS_DIR, row["mission"])
        async with httpx.AsyncClient() as c:
            r = await c.get(f"{cfg['tool_server']}/tools", timeout=5)
        static_ctx = r.text + "\n" + cfg.get("skill_text", "")
    except Exception:
        pass   # tool server down → verify vẫn chạy, chỉ thiếu nguồn mô-tả
    return {"session_id": sid, **verify_session(t._events(sid), static_ctx)}


@router.get("/missions/{mission}/stats")
async def mission_stats(mission: str, tag: str | None = None):
    """Mission stats (TopBar runs/pass%/cost). tag = scope to one train round (option a: whole
    screen follows the selected round); empty = all rounds."""
    return _trace_for(mission).stats(mission, tag)


@router.get("/missions/{mission}/frictions")
async def mission_frictions(mission: str):
    return {"mission": mission, "frictions": _trace_for(mission).frictions(mission)}


@router.get("/missions/{mission}/tools")
async def mission_tools(mission: str):
    """CATALOG of a mission's current tools (TOOLS nav) — proxies GET /tools of the tool server
    (single-source: SCHEMAS in tools/server.py; writing a new tool shows up AUTOMATICALLY, no manual
    registration) + usage/error/latency counts from the ledger."""
    cfg = load_mission_cfg(MISSIONS_DIR, mission)
    try:
        async with httpx.AsyncClient() as c:
            r = await c.get(f"{cfg['tool_server']}/tools", timeout=5)
        raw = r.json()
        schemas = raw.get("tools", raw)          # tool server bọc {"tools": {...}, "gọi thế nào": ...}
    except Exception as e:
        return {"error": "TOOL_SERVER_KHÔNG_TRẢ_LỜI", "reason": f"{cfg['tool_server']}/tools — "
                f"{e.__class__.__name__}", "next": "kiểm tra tool server đã chạy chưa (/health)"}
    usage = _trace_for(mission).stats(mission).get("tool_usage", {})
    return {"mission": mission, "tool_server": cfg["tool_server"],
            "gọi thế nào": raw.get("gọi thế nào"),
            "tools": [{"name": name, "schema": schema, "usage": usage.get(name)}
                      for name, schema in schemas.items()],
            "never_called": [n for n in schemas if n not in usage]}


@router.get("/missions/{mission}/tools/{tool_name}/calls")
async def tool_calls_history(mission: str, tool_name: str, limit: int = 50,
                             errors_only: bool = False):
    """ANALYZE ONE TOOL: in/out history of every call of a tool across sessions (inspect payloads to tune the tool)."""
    return _trace_for(mission).tool_history(mission, tool_name, limit, errors_only)
