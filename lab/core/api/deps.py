"""State + helpers SHARED by every router (L2 refactor 12/7) — a LEAF of the api layer.

Routers import FROM here (live state _traces/_sessions + _spawn/_trace_for...). deps.py imports only
store/grading/runtime/config — does NOT import routers, does NOT import app → 0 circular.

IMPORTANT: _traces/_sessions are SHARED dicts — routers only MUTATE (`_sessions[sid]=`, `.pop`),
never rebind. A rebind (`_sessions = {}`) would fork the copy → break it. Nowhere rebinds (grep'd 12/7).
"""
from __future__ import annotations

import asyncio
import os
import time
from pathlib import Path

import httpx

from config import load_mission_cfg
from runtime.providers import Providers
from runtime.session import StudentSession
from store.db import Trace
from versioning import compose_tool_version, skill_version

# anchored on __file__ (core/api/deps.py → battle/) to be cwd-independent; override via env MISSIONS_DIR.
_BATTLE_ROOT = Path(__file__).resolve().parent.parent.parent
MISSIONS_DIR = Path(os.environ.get("MISSIONS_DIR", _BATTLE_ROOT / "missions")).resolve()
UI_FILE = Path(__file__).parent / "ui" / "index.html"
PROVIDERS = Providers(MISSIONS_DIR.parent)

_traces: dict[str, Trace] = {}
_sessions: dict[str, StudentSession] = {}


# ---------- idle-TTL reaper (BE-1 12/7, boss steer: keeping a session alive is a FEATURE, TTL cleans) ----------
# Each StudentSession pins a claude CLI subprocess (~315MB) until disconnect. Do NOT close-on-idle
# (multi-turn /say, contesting a grade, the teacher asking follow-ups all NEED a live session). The
# reaper scans in the background: a session quiet (last_activity) past the TTL → close + pop. The
# ledger is intact; a later /say hits KHÔNG_SỐNG → replay is ready.


def _idle_ttl_sec() -> float:
    """TTL read from configs/_base_.yaml `runtime.idle_ttl_sec` (tunable). Default 900s = 15 min.
    Env RUNTIME_IDLE_TTL_SEC overrides (test-mode uses a short TTL so verification needn't wait 15')."""
    env = os.environ.get("RUNTIME_IDLE_TTL_SEC")
    if env:
        try:
            return float(env)
        except ValueError:
            pass
    try:
        import yaml
        base = MISSIONS_DIR.parent / "configs" / "_base_.yaml"
        rt = (yaml.safe_load(base.read_text()) or {}).get("runtime") or {}
        return float(rt.get("idle_ttl_sec", 900))
    except Exception:
        return 900.0


REAP_SCAN_SEC = 30.0   # reaper scan cadence (much smaller than TTL; a low test TTL still scans in time)


async def _close_and_pop(sid: str) -> bool:
    """Close a session (if a client is still live) + drop it from _sessions. Shared by reaper +
    delete + shutdown. Arch 1: a session has almost always self-close-on-done'd so client=None →
    just pop the entry. close() is idempotent."""
    sess = _sessions.get(sid)
    if sess is None:
        return False
    await sess.close()          # no-op if already closed; the cross-task wrap is inside
    _sessions.pop(sid, None)
    return True


async def _reap_idle_sessions() -> None:
    """SAFETY NET (Arch 1 — boss downgraded the reaper 12/7): the main path is close-on-done, a
    session frees its subprocess right after every turn. The reaper only scans _sessions entries that
    were ABANDONED (no follow-up /say) past the TTL → pop to keep the map tidy (+ close as a fallback
    for the rare session with a still-live client). Log one line per reap."""
    while True:
        ttl = _idle_ttl_sec()
        scan = min(REAP_SCAN_SEC, max(1.0, ttl / 3))   # test-mode TTL ngắn vẫn quét đủ mịn
        await asyncio.sleep(scan)
        now = time.monotonic()
        stale = [(sid, int(now - s.last_activity)) for sid, s in list(_sessions.items())
                 if now - s.last_activity >= ttl and not s._lock.locked()]
        for sid, idle_s in stale:
            had_client = _sessions.get(sid) and _sessions[sid].client is not None
            if await _close_and_pop(sid):
                tag = "closed live" if had_client else "popped idle entry"
                print(f"[reaper] {tag} {sid[:8]} (im {idle_s}s ≥ TTL {int(ttl)}s)", flush=True)


def _trace_for(mission: str) -> Trace:
    if mission not in _traces:
        _traces[mission] = Trace(load_mission_cfg(MISSIONS_DIR, mission)["trace_db"])
    return _traces[mission]


def _load_all_traces() -> None:
    for db in MISSIONS_DIR.glob("*/ledger/trace.db"):
        mission = db.parent.parent.name
        if mission not in _traces:
            _traces[mission] = Trace(db)


def _find_trace(sid: str) -> Trace | None:
    _load_all_traces()
    for t in _traces.values():
        if t.conn.execute("SELECT 1 FROM sessions WHERE id=?", [sid]).fetchone():
            return t
    return None


def _rehydrate_session(sid: str) -> StudentSession | None:
    """REBUILD a StudentSession from the LEDGER (after a reaper pop / server restart) so /say can
    revive. Reads mission/model/provider/cli_session_id from sessions. A custom_bridge session
    (grader/teacher — the factory bridge isn't persisted) canNOT resume; returns None so /say falls
    back to replay. An empty cli_session_id also returns None (never finished a turn → no transcript).
    Puts it back into _sessions."""
    t = _find_trace(sid)
    if not t:
        return None
    row = t.conn.execute(
        "SELECT mission, model, provider, cli_session_id, tags FROM sessions WHERE id=?",
        [sid]).fetchone()
    if not row or not row["cli_session_id"]:
        return None
    tags = row["tags"] or ""
    if '"grader"' in tags or '"teacher"' in tags:   # custom_bridge can't be rebuilt from the ledger
        return None
    mission = row["mission"]
    cfg = load_mission_cfg(MISSIONS_DIR, mission)
    PROVIDERS.reload()
    try:
        _pname, penv = PROVIDERS.resolve_env(row["provider"])
    except KeyError:
        penv = {}
    sess = StudentSession(mission, cfg, t, sid)
    sess.cli_session_id = row["cli_session_id"]
    sess._model, sess._provider_env = row["model"], penv
    sess._closed = True             # no client yet → /say will revive
    _sessions[sid] = sess
    return sess


# memo per tool_server URL: (fetched_monotonic, tool_version, world_version). Version của 1 PROCESS
# là HẰNG SỐ suốt đời process; §6 cấm restart :8950 giữa lô → 1 burst lô dùng lại 1 lần fetch. TTL ngắn
# để bắt được restart HỢP LỆ (giữa 2 lô) trong ~1 phút. Tránh httpx.get ĐỒNG BỘ chặn event-loop mỗi spawn.
_SERVED_VER_CACHE: dict[str, tuple[float, str | None, str | None]] = {}
_SERVED_VER_TTL = 60.0


def _served_versions(tool_server: str | None) -> tuple[str | None, str | None]:
    """(tool_version, world_version) TỪ PROCESS tool server đang phục vụ — /health tự khai code_version
    (sha6 tools/ tính LÚC PROCESS START, không tính lại mỗi call) + world_version (as_of·seedsha6).
    Đây là bản ghi cái ĐÃ CHẠY, không phải cái trên đĩa → mới bắt được 'quên restart'. Server cũ/không
    trả/timeout → (None, None), KHÔNG chặn spawn (bài vẫn chạy được, chỉ mất version-trail phiên đó).
    MEMO 60s/URL: fetch đồng bộ nhưng 1 lần/phút, không chặn event-loop mỗi spawn trong lô lớn."""
    if not tool_server:
        return None, None
    hit = _SERVED_VER_CACHE.get(tool_server)
    if hit and (time.monotonic() - hit[0]) < _SERVED_VER_TTL:
        return hit[1], hit[2]
    try:
        h = httpx.get(f"{tool_server.rstrip('/')}/health", timeout=2.0).json()
        tv, wv = h.get("code_version"), h.get("world_version")
    except Exception:
        tv, wv = None, None
    _SERVED_VER_CACHE[tool_server] = (time.monotonic(), tv, wv)
    return tv, wv


def _spawn(mission: str, question: str, model: str | None, batch_id: str | None = None,
           parent: str | None = None, author: str | None = None,
           provider: str | None = None, tags: list[str] | None = None,
           cfg_override: dict | None = None, first_message: str | None = None,
           store: str | None = None, multi_turn: bool = False) -> str:
    cfg = load_mission_cfg(MISSIONS_DIR, mission, store=store)
    if cfg_override:
        # grader-chat (11/7): swap skill_text=rubric, no_tools, form off — still same runtime + ledger
        cfg = {**cfg, **cfg_override}
    PROVIDERS.reload()                      # edit .env/providers.yaml then call again takes effect, no restart
    pname, penv = PROVIDERS.resolve_env(provider)   # KeyError → caller returns an agent-language error
    trace = _trace_for(mission)
    # version-lock (13/7): skill_version từ FILE GỐC (không str(skill_path) như trước, cũng không hash
    # cfg["skill_text"] runtime — text đó có user_context trộn vào). tool/world_version LẤY TỪ PROCESS
    # đang phục vụ (tool server tự khai qua /health) — KHÔNG dir_sha6 tại chỗ, nếu không audit-trail nói
    # dối về cái đã CHẠY và stale-detector vô nghĩa. Server cũ/không trả → null (không chặn spawn).
    skill_v = skill_version(cfg["skill_path"])
    tool_v, world_v = _served_versions(cfg.get("tool_server"))
    # phủ builtin (Phase-B gap): mission có builtin_tools → tool_version thêm hậu tố +b<sha6 builtins.py>
    # (builtin do core nạp lúc spawn, hash đĩa = code đã chạy). Compose SAU memo — memo chỉ cache fetch
    # mạng (không phụ thuộc builtin), suffix rẻ tính mỗi spawn. cfg đã merge cfg_override nên đúng phiên này.
    tool_v = compose_tool_version(tool_v, cfg.get("builtin_tools"))
    sid = trace.new_session(mission, question, skill_version=skill_v,
                            tool_version=tool_v, world_version=world_v,
                            model=model or cfg["model"], batch_id=batch_id, parent=parent,
                            author=author, provider=pname, tags=tags)
    sess = StudentSession(mission, cfg, trace, sid)
    _sessions[sid] = sess

    async def _safe_start() -> None:
        # CLOSE-ON-DONE (Arch 1, boss decision 12/7): start() self-close-on-done's at the end of the
        # turn (finally inside start) → subprocess freed AT ONCE, no park needed. This task just runs
        # start + catches errors. sess STAYS in _sessions (client closed, cli_session_id kept) so a
        # later /say can REVIVE; the idle-TTL reaper cleans the ledger entry if the session is fully
        # abandoned. An uncaught exception = a "running" zombie (11/7).
        try:
            # multi_turn: hoãn phiếu phản hồi tới lượt cuối (say final=True) — chống pain phiếu-giữa-lượt
            await sess.start(question, model, provider_env=penv, first_message=first_message,
                             defer_feedback=multi_turn)
        except Exception as e:
            trace.set_status(sid, "error", error=f"{e.__class__.__name__}: {e}")
            # start()'s finally already _do_close'd (freed RAM). Warn if cli_session_id wasn't captured
            # in time → this session canNOT resume (keep a trace via log + resume_failed column, do NOT keep the subprocess).
            if not sess.cli_session_id:
                trace.set_status(sid, "error", resume_failed="1")
                print(f"[spawn] {sid[:8]} lỗi TRƯỚC khi có cli_session_id → không resume được: "
                      f"{e.__class__.__name__}: {e}", flush=True)

    asyncio.create_task(_safe_start())
    return sid
