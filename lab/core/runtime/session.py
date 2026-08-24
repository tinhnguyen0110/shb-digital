"""Generic SDK loop for the STUDENT — mission-agnostic. v2 (11/7):
tool_call id from the SDK (F2) · usage/cache per message (F3) · rate_limit event · per-session lock
(many concurrent /say don't collide — V2) · author nullable on lead_note.
Harness: setting_sources=[] + tools=[] (small tool set loaded directly — no builtin, no defer).
"""
from __future__ import annotations

import asyncio
import time
from pathlib import Path
from typing import Any

from claude_agent_sdk import (AssistantMessage, ClaudeAgentOptions, ClaudeSDKClient,
                              ResultMessage, TextBlock, ThinkingBlock, ToolUseBlock)
from claude_agent_sdk._errors import ProcessError

from runtime.bridge import build_bridge
from store.db import Trace

try:
    from claude_agent_sdk import RateLimitEvent
except ImportError:  # SDK cũ
    RateLimitEvent = ()  # type: ignore[assignment]


class StudentSession:
    """One student session: 1 live SDK client + the machine ledger. Lock serializes every turn (V2)."""

    def __init__(self, mission: str, cfg: dict[str, Any], trace: Trace, sid: str):
        self.mission, self.cfg, self.trace, self.sid = mission, cfg, trace, sid
        self.client: ClaudeSDKClient | None = None
        self._lock = asyncio.Lock()   # 2 người /say cùng lúc → xếp hàng, không đâm SDK client
        # last_activity (BE-1 12/7): the idle-TTL reaper uses this to know how long a session has
        # been "quiet". monotonic (independent of wall-clock adjustments). Touched on every logged
        # event + every query sent to the SDK.
        self.last_activity: float = time.monotonic()
        self.cli_session_id: str | None = None   # id transcript CLI (bắt từ ResultMessage) để resume
        self._closed = False          # _do_close idempotent; revive-on-say kiểm cờ này
        self._model: str | None = None
        self._provider_env: dict[str, str] | None = None
        # ANYIO CANCEL-SCOPE (case 12/7): whichever task client.connect() enters its cancel-scope in,
        # disconnect() MUST run in THAT SAME task. CLOSE-ON-DONE (boss decision 12/7): start()/say()
        # self-close AT the end of the turn, IN the task that connected → never a cross-task
        # disconnect. A follow-up /say = revive from cli_session_id (resume PASS). → no need for a
        # park/Event/lifecycle-task anymore.

    def _log(self, etype: str, payload: dict[str, Any]) -> None:
        self.last_activity = time.monotonic()
        self.trace.event(self.sid, etype, payload)

    def _build_options(self, model: str | None, provider_env: dict[str, str] | None,
                       resume: str | None = None) -> ClaudeAgentOptions:
        # bridge/mcp are REBUILT on every connect (including revive) — the _log callback anchors on
        # self, and the tool-server bridge is stateless so rebuilding is harmless; resume= makes the
        # CLI load the old transcript.
        if self.cfg.get("custom_bridge"):
            server, allowed = self.cfg["custom_bridge"](self._log, self.sid)
            mcp = server if isinstance(server, dict) else {"cham": server}
        elif self.cfg.get("no_tools"):
            mcp, allowed = {}, []
        else:
            on_fb = (lambda data: self.trace.add_feedback(self.sid, data)) if self.cfg.get("feedback") else None
            mcp, allowed = build_bridge(self.cfg["tool_server"], self._log, on_feedback=on_fb,
                                        builtins=self.cfg.get("builtin_tools"),
                                        language=self.cfg.get("language", "vi"),
                                        feedback_schema=self.cfg.get("feedback_schema"),
                                        run_ns=self.sid)
            # build_bridge trả DICT {tools: biz, common: core} (2 ns tách chung/riêng 14/7) — mount thẳng
        return ClaudeAgentOptions(
            system_prompt=self.cfg["skill_text"],
            model=model or self.cfg["model"],
            mcp_servers=mcp,
            tools=[],                    # bộ tool nhỏ: không builtin, MCP nạp thẳng không defer
            allowed_tools=allowed,
            permission_mode="dontAsk",
            setting_sources=[],          # harness sạch
            max_turns=self.cfg["max_turns"],
            max_budget_usd=self.cfg["max_budget_usd"],
            cwd=str(Path(self.cfg["trace_db"]).parent),   # cwd PHẢI khớp để resume thấy transcript (#555)
            # multi-provider (DevCrew sdk_config pattern): env per-session, doesn't touch process env;
            # empty/None = the claude-cli subscription path as before
            env=provider_env or {},
            resume=resume,               # None = phiên mới; id = nạp transcript CLI cũ (kill-resume)
        )

    async def _emit_feedback(self) -> None:
        """PHIẾU PHẢN HỒI — 1 lượt riêng SAU câu trả lời cuối (attention câu chính sạch). Multi-turn:
        chỉ gọi ở lượt CUỐI kịch bản (say final=True), KHÔNG mỗi lượt (pain phiếu-giữa-lượt 14/7)."""
        if not self.cfg.get("feedback"):
            return
        async with self._lock:
            msg = ("[HỆ THỐNG] Bài xong. Điền phiếu phản hồi vận hành qua tool "
                   "nop_phieu_phan_hoi (1 lần) — trung thực, không có gì thì để trống các mục.")
            self._log("harness_note", {"text": msg})
            await self.client.query(msg)
            await self._consume()

    async def start(self, question: str, model: str | None = None,
                    provider_env: dict[str, str] | None = None,
                    first_message: str | None = None,
                    defer_feedback: bool = False) -> None:
        # no_tools (grader-chat 11/7): a pure-conversation session — no CRM bridge, no feedback form;
        # custom_bridge (teacher session 12/7): callable(log_event) -> (server, allowed);
        # first_message = the REAL first-turn content (e.g. the grading packet) when sessions.question
        # is just a label
        self._model, self._provider_env = model, provider_env   # lưu để revive dựng lại đúng
        self.client = ClaudeSDKClient(options=self._build_options(model, provider_env))
        await self.client.connect()
        try:
            async with self._lock:
                msg0 = first_message or question
                self._log("user", {"text": msg0})
                await self.client.query(msg0)
                await self._consume()
            # defer_feedback (multi-turn 14/7): phiên nhiều lượt → HOÃN phiếu tới lượt cuối (say final=True),
            # KHÔNG bắn sau lượt 1 (pain phiếu-giữa-lượt: agent nộp phiếu rồi lại làm tiếp). Phiên đơn:
            # defer=False → bắn ngay như cũ (byte-tương thích).
            if not defer_feedback:
                await self._emit_feedback()
        finally:
            # CLOSE-ON-DONE (boss decision 12/7): natural end of life → close RIGHT HERE in this task
            # (the task connected → disconnect is valid, no cancel-scope issue). Frees ~315MB at once.
            # A follow-up /say will revive from cli_session_id. finally: even an error mid-turn won't leak.
            # UNDER THE LOCK (race case 12/7): disconnect MUST finish BEFORE a /say can revive —
            # otherwise revive builds a new CLI with resume=<id> while the old CLI still holds the
            # transcript → the session hangs silently (status stuck 'running', 0 events). The lock
            # serializes: /say waits for close to finish then revives cleanly, or wins the lock first
            # and reuses the still-live old client (no revive needed).
            async with self._lock:
                await self._do_close()

    async def revive(self) -> bool:
        """REBUILD the client to keep talking (after close-on-done / restart / reaper). Returns True
        if READY to ask (whether resume matched OR fresh-fallback). DevCrew runner.py retry-fresh pattern:
        - has cli_session_id → connect resume=id. connect() raising ProcessError = the CLI transcript
          is gone (expired/deleted) → RECORD resume_failed into the ledger + an event, then FRESH
          connect (context lost but the session still usable) instead of giving up.
        - no id (never finished a turn) → fresh straight away.
        Same-id verify (#555 cwd) is done in _capture_cli_session_id on the next turn (mismatch → resume_failed)."""
        self._closed = False
        resume = self.cli_session_id
        try:
            self.client = ClaudeSDKClient(
                options=self._build_options(self._model, self._provider_env, resume=resume))
            await self.client.connect()
            return True
        except ProcessError as e:
            if not resume:
                print(f"[revive] {self.sid[:8]} connect fresh lỗi: {e}", flush=True)
                self.client = None; self._closed = True   # don't leave a poisoned handle (next say → dead CLI → hang)
                return False
            # resume transcript is dead → record a trace + fresh (don't lose the session)
            self._log("resume_failed", {"text": f"resume {resume[:8]} chết ({e.__class__.__name__}) "
                                                "— mở phiên mới, mất context cũ"})
            self.trace.set_status(self.sid, self.trace.get(self.sid)["status"], resume_failed="1")
            print(f"[revive] {self.sid[:8]} resume {resume[:8]} chết → fresh", flush=True)
            try:
                self.client = ClaudeSDKClient(
                    options=self._build_options(self._model, self._provider_env, resume=None))
                await self.client.connect()
                self.cli_session_id = None   # old id is useless; the fresh turn will capture a new one
                return True
            except ProcessError as e2:
                print(f"[revive] {self.sid[:8]} fresh cũng lỗi: {e2}", flush=True)
                self.client = None; self._closed = True   # don't leave a poisoned handle
                return False

    async def say(self, message: str, author: str | None = None, role: str = "lead_note",
                  final: bool = False) -> None:
        """Interject (lead) or the next user turn — serialized via the lock. REVIVE if the session is
        already closed (close-on-done): rebuild the resume client, ask, then CLOSE-ON-DONE again.
        final=True (lượt CUỐI kịch bản multi-turn): bắn phiếu phản hồi SAU lượt này (phiên start với
        defer_feedback=True đã hoãn phiếu — đây là chỗ nó được bắn, đúng lượt cuối)."""
        emit_fb = False
        async with self._lock:
            if self.client is None or self._closed:
                ok = await self.revive()
                if not ok:
                    self._log("error", {"text": "revive thất bại — không có/không khớp cli_session_id"})
                    self.trace.set_status(self.sid, "error", error="revive_failed")
                    return
            try:
                self._log(role, {"text": message, "author": author})
                self.trace.set_status(self.sid, "running")
                await self.client.query(message)
                await self._consume()
                emit_fb = final and role == "user"   # bắn phiếu SAU (ngoài lock — _emit_feedback tự lấy lock)
            finally:
                # lượt cuối: bắn phiếu TRƯỚC close nhưng NGOÀI lock (lock không reentrant → deadlock).
                # Tạm thời KHÔNG close nếu còn phải bắn phiếu; close sau phiếu.
                if not emit_fb:
                    await self._do_close()   # close-on-done for the /say turn too (Arch 1)
        if emit_fb:
            await self._emit_feedback()      # lấy lock riêng, client còn sống
            await self._do_close()

    async def interrupt(self) -> None:
        if self.client:
            await self.client.interrupt()
        self.trace.set_status(self.sid, "interrupted")

    async def _do_close(self) -> None:
        # the REAL disconnect — called IN the task that connected (start/say). disconnect() = the ONLY
        # place that kills the claude CLI subprocess (~315MB/session) — missing it = leak to OOM (case
        # BE-1 12/7). Idempotent.
        if self._closed:
            return
        self._closed = True
        if self.client:
            try:
                await self.client.disconnect()
            finally:
                self.client = None

    async def close(self) -> None:
        # EXTERNAL API (reaper/delete). Arch 1: a session has almost always self-close-on-done'd so
        # client=None → this just clears the flag. If (rarely) a client is still live due to an odd
        # error, disconnect here MIGHT be cross-task → wrap in try; on failure the subprocess is left
        # to the reaper/OS; don't break the caller's flow.
        try:
            await self._do_close()
        except Exception as e:
            print(f"[close] {self.sid[:8]} disconnect lỗi (cross-task?): {e.__class__.__name__}", flush=True)
            self.client = None
            self._closed = True

    async def _consume(self) -> None:
        try:
            async for msg in self.client.receive_response():
                if isinstance(msg, AssistantMessage):
                    usage = msg.usage or {}
                    u = {"in": usage.get("input_tokens"), "out": usage.get("output_tokens"),
                         "cache_read": usage.get("cache_read_input_tokens")}
                    for block in msg.content:
                        if isinstance(block, TextBlock):
                            self._log("assistant_text", {"text": block.text, "usage": u})
                        elif isinstance(block, ThinkingBlock):
                            # FULL text (boss order 11/7 — truncating at 500 made the TRACE stubby +
                            # the token badge wrong); only drop the signature. SQLite ledger handles
                            # it, unrelated to the model's context.
                            self._log("thinking", {"text": block.thinking})
                        elif isinstance(block, ToolUseBlock):
                            # F2: tool_call logged FROM the SDK — has the exact id
                            self._log("tool_call", {"id": block.id, "tool": block.name.split("__")[-1],
                                                    "args": block.input})
                elif RateLimitEvent and isinstance(msg, RateLimitEvent):
                    info = msg.rate_limit_info
                    self._log("rate_limit", {"status": getattr(info, "status", None),
                                             "type": getattr(info, "rate_limit_type", None),
                                             "resets_at": getattr(info, "resets_at", None)})
                elif isinstance(msg, ResultMessage):
                    usage = msg.usage or {}
                    self._log("result", {"subtype": msg.subtype, "stop_reason": msg.stop_reason,
                                         "num_turns": msg.num_turns, "cost_usd": msg.total_cost_usd,
                                         "duration_ms": msg.duration_ms,
                                         "usage": {"in": usage.get("input_tokens"),
                                                   "out": usage.get("output_tokens"),
                                                   "cache_read": usage.get("cache_read_input_tokens")}})
                    extra = self._capture_cli_session_id(getattr(msg, "session_id", None))
                    self.trace.set_status(
                        self.sid, "error" if msg.is_error else "idle",
                        cost_usd=msg.total_cost_usd,
                        input_tokens=usage.get("input_tokens"),
                        output_tokens=usage.get("output_tokens"),
                        cache_read_tokens=usage.get("cache_read_input_tokens"),
                        num_turns=msg.num_turns, **extra)
        except Exception as e:
            self._log("error", {"text": str(e)})
            self.trace.set_status(self.sid, "error", error=str(e))

    def _capture_cli_session_id(self, sid_from_cli: str | None) -> dict[str, str]:
        """Capture the CLI transcript id from ResultMessage (every result incl. error — kill-resume).
        Returns a column dict to fold into set_status (one UPDATE). Set once on the first; on later
        turns VERIFY it matches — a mismatch = revive opened a wrong new session (#555) → resume_failed
        to keep a trace, do NOT overwrite the original id."""
        if not sid_from_cli:
            return {}
        if self.cli_session_id is None:
            self.cli_session_id = sid_from_cli
            return {"cli_session_id": sid_from_cli}
        if sid_from_cli != self.cli_session_id:
            print(f"[revive] {self.sid[:8]} LỆCH id: chờ {self.cli_session_id[:8]} "
                  f"nhận {sid_from_cli[:8]} → resume_failed (bẫy #555 cwd)", flush=True)
            return {"resume_failed": "1"}
        return {}
