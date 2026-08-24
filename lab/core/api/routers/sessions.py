"""Router sessions (L2 refactor 12/7 — split from api/app.py).
Path + response shape UNCHANGED. State/helper chung ở api.deps."""
from __future__ import annotations

import asyncio

from fastapi import APIRouter
from pydantic import BaseModel

from api.deps import (_close_and_pop, _find_trace, _load_all_traces, _rehydrate_session,
                      _sessions, _spawn, _traces)

router = APIRouter()


# ---------- sessions ----------

class NewSession(BaseModel):
    mission: str
    question: str
    model: str | None = None
    author: str | None = None
    provider: str | None = None   # tên trong configs/providers.yaml; bỏ trống = default (claude-cli)
    tags: list[str] | None = None
    store: str | None = None      # multi-tenant (14/7): override store (train A / tốt nghiệp B / C) —
                                  # render user_context_template; bỏ trống = default trong config
    multi_turn: bool = False      # kịch bản nhiều lượt (14/7): hoãn phiếu phản hồi tới lượt cuối
                                  # (say final=True) — chống pain phiếu-giữa-lượt


class Say(BaseModel):
    message: str
    author: str | None = None
    role: str = "lead_note"   # "lead_note" (xen) | "user" (lượt user tiếp — multi-turn)
    final: bool = False       # lượt CUỐI kịch bản multi-turn → bắn phiếu phản hồi sau lượt này


@router.post("/sessions")
async def create_session(body: NewSession):
    try:
        sid = _spawn(body.mission, body.question, body.model, author=body.author,
                     provider=body.provider, tags=body.tags, store=body.store,
                     multi_turn=body.multi_turn)
    except KeyError as e:
        return {"error": "PROVIDER", "reason": str(e.args[0]),
                "next": "GET /models xem danh sách provider + has_key"}
    return {"session_id": sid, "mission": body.mission, "status": "running"}


@router.post("/sessions/{sid}/say")
async def say(sid: str, body: Say):
    sess = _sessions.get(sid)
    if not sess:
        # session was reaper-popped / server restarted → try to REHYDRATE from the ledger (revive
        # resume=cli_session_id happens inside sess.say). Can't rebuild (custom_bridge / no id yet) → replay.
        sess = _rehydrate_session(sid)
        if not sess:
            return {"error": "KHÔNG_SỐNG",
                    "reason": f"Session '{sid}' không sống + không resume được (chưa có transcript "
                    "hoặc phiên chấm/giáo viên) — hỏi tiếp bằng replay.",
                    "next": f"POST /sessions/{sid}/replay"}
    role = body.role if body.role in ("lead_note", "user") else "lead_note"
    asyncio.create_task(sess.say(body.message, body.author, role, final=body.final))
    return {"ok": True, "session_id": sid, "queued": sess._lock.locked()}


@router.post("/sessions/{sid}/interrupt")
async def interrupt(sid: str):
    sess = _sessions.get(sid)
    if not sess:
        return {"error": "KHÔNG_SỐNG", "reason": f"Session '{sid}' không sống trong runtime này."}
    # interrupt = STOP THE TURN, does NOT end the session (kept alive for follow-up /say/contest). The
    # subprocess is still pinned — the idle-TTL reaper cleans it (last_activity frozen at the last event), or delete force-closes.
    await sess.interrupt()
    return {"ok": True}


@router.post("/sessions/{sid}/replay")
async def replay(sid: str, author: str | None = None, model: str | None = None,
                 provider: str | None = None):
    """Re-run this session's FIRST QUESTION → a new session (B7/E4). Defaults to KEEPING the original
    model+provider (compare under the same conditions); pass ?model= / ?provider= to replay cross-model (compare tiers)."""
    t = _find_trace(sid)
    if not t:
        return {"error": "KHÔNG_THẤY"}
    old = t.conn.execute("SELECT mission, question, model, provider FROM sessions WHERE id=?",
                         [sid]).fetchone()
    try:
        new_sid = _spawn(old["mission"], old["question"], model or old["model"], parent=sid,
                         author=author, provider=provider or old["provider"])
    except KeyError as e:
        return {"error": "PROVIDER", "reason": str(e.args[0])}
    return {"session_id": new_sid, "parent": sid}


@router.get("/sessions/{sid}")
async def get_session(sid: str):
    t = _find_trace(sid)
    return t.get(sid) if t else {"error": "KHÔNG_THẤY"}


@router.get("/sessions")
async def list_sessions(mission: str | None = None, limit: int = 50, status: str | None = None,
                        model: str | None = None, verdict: str | None = None,
                        q: str | None = None, batch_id: str | None = None,
                        since: str | None = None, include_archived: bool = False,
                        tag: str | None = None, exclude_tag: str | None = None):
    _load_all_traces()
    out = []
    for t in _traces.values():
        out += t.list(mission, limit, status, model, verdict, q, batch_id, since,
                      include_archived, tag, exclude_tag)
    return {"sessions": sorted(out, key=lambda s: s["started_at"], reverse=True)[:limit]}


class BulkIds(BaseModel):
    ids: list[str]
    archived: bool = True


@router.post("/sessions/archive")
async def archive_sessions(body: BulkIds):
    """Bulk archive/unarchive — hide from the default list, KEEP THE LEDGER (A8)."""
    _load_all_traces()
    n = sum(t.set_archived(body.ids, body.archived) for t in _traces.values())
    return {"ok": True, "updated": n, "archived": body.archived}


@router.post("/sessions/delete")
async def delete_sessions(body: BulkIds):
    """Bulk HARD delete — only for test junk; if a sample is already in the stats, archive instead."""
    _load_all_traces()
    live = [i for i in body.ids if i in _sessions]
    # A NON-running session still pinned in the runtime (interrupted / idle / error — subprocess stuck
    # until the reaper TTL cleans it) → FORCE close+pop now so it can be deleted (BE-1 12/7, case d). Only
    # a 'running' session is blocked — it's doing a real answer, don't cut it off.
    busy = []
    for sid in live:
        t = _find_trace(sid)
        row = t.conn.execute("SELECT status FROM sessions WHERE id=?", [sid]).fetchone() if t else None
        if row and row["status"] == "running":
            busy.append(sid)
        else:
            await _close_and_pop(sid)   # interrupted/idle/error → giết subprocess + pop
    if busy:
        return {"error": "ĐANG_SỐNG", "reason": f"Session {busy} đang chạy (status running).",
                "next": "Interrupt trước rồi xoá."}
    n = sum(t.delete_sessions(body.ids) for t in _traces.values())
    return {"ok": True, "deleted": n}
