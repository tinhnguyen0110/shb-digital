"""[BACKEND] Test T20-2 — role_sub_route NỐI vào `run_sub_turn` (integration, DB thật).

Chặn TRƯỚC `ClaudeSDKClient` (tiền lệ test_orch_invariant.py) để đọc `ClaudeAgentOptions.model`
THẬT mà `run_sub_turn` build ra qua `_build_sub_options` — không cần SDK subprocess/model thật.

Verification ĐINH (dispatch plan_sprint_20.md T20-2): conv provider=claude-cli + env
`SHB_ROLE_MODEL_CREDIT=sonnet` → task credit build model=sonnet, task legal CÙNG CONV vẫn haiku
(2 role 2 model TRONG 1 conv — đúng đích đề bài S20). Bỏ env → cả hai như cũ (haiku mặc định,
0 đổi hành vi mặc định khi role không khai gì).
"""

from __future__ import annotations

import claude_agent_sdk
import psycopg2

from app.db.config import DATABASE_URL
from app.orch import main_session, store
from app.orch.store import Task

from .conftest import requires_db


class _StopHere(Exception):
    """Sentinel dừng run_sub_turn NGAY khi ClaudeAgentOptions đã build xong (trước connect thật)."""


async def _run_and_capture_model(monkeypatch, task: Task) -> str | None:
    captured: dict[str, object] = {}

    def _fake_client(*, options):
        captured["model"] = options.model
        raise _StopHere

    # run_sub_turn LOCAL-import ClaudeSDKClient từ claude_agent_sdk → monkeypatch tại nguồn module
    # (khớp tiền lệ test_orch_invariant.py::test_ctx_task_not_leaked_from_sub_to_main_reentrant).
    monkeypatch.setattr(claude_agent_sdk, "ClaudeSDKClient", _fake_client, raising=False)
    try:
        await main_session.run_sub_turn(task)
    except _StopHere:
        pass
    return captured.get("model")


def _cleanup_conv(conv_id: str) -> None:
    c = psycopg2.connect(DATABASE_URL)
    c.autocommit = True
    with c.cursor() as cur:
        cur.execute("DELETE FROM tasks WHERE conv_id::text=%s", (conv_id,))
        cur.execute("DELETE FROM conversations WHERE id::text=%s", (conv_id,))
    c.close()


@requires_db
async def test_role_model_env_2_roles_1_conv_credit_sonnet_legal_haiku(monkeypatch):
    monkeypatch.setenv("SHB_ROLE_MODEL_CREDIT", "sonnet")
    conv = await store.create_conversation("u-t20-2", "ca t20-2", provider="claude-cli")
    conv_id = conv["id"]
    try:
        credit_task = Task(id="t20-2-credit", conv_id=conv_id, role="credit", title="x", status="queued", input="brief")
        legal_task = Task(id="t20-2-legal", conv_id=conv_id, role="legal", title="x", status="queued", input="brief")
        credit_model = await _run_and_capture_model(monkeypatch, credit_task)
        legal_model = await _run_and_capture_model(monkeypatch, legal_task)
        assert credit_model == "sonnet"
        assert legal_model == "haiku"  # legal KHÔNG khai gì → SUB_MODEL mặc định, KHÔNG lây sonnet
    finally:
        _cleanup_conv(conv_id)


@requires_db
async def test_no_env_both_roles_default_haiku_byte_for_byte(monkeypatch):
    """Bỏ mọi env role_models → 2 role CÙNG haiku — 0 đổi hành vi mặc định (D-45b (c) giữ nguyên)."""
    monkeypatch.delenv("SHB_ROLE_MODEL_CREDIT", raising=False)
    monkeypatch.delenv("SHB_ROLE_PROVIDER_CREDIT", raising=False)
    monkeypatch.delenv("SHB_ROLE_MODEL_LEGAL", raising=False)
    monkeypatch.delenv("SHB_ROLE_PROVIDER_LEGAL", raising=False)
    conv = await store.create_conversation("u-t20-2b", "ca t20-2b", provider="claude-cli")
    conv_id = conv["id"]
    try:
        credit_task = Task(
            id="t20-2b-credit", conv_id=conv_id, role="credit", title="x", status="queued", input="brief"
        )
        legal_task = Task(id="t20-2b-legal", conv_id=conv_id, role="legal", title="x", status="queued", input="brief")
        assert await _run_and_capture_model(monkeypatch, credit_task) == "haiku"
        assert await _run_and_capture_model(monkeypatch, legal_task) == "haiku"
    finally:
        _cleanup_conv(conv_id)
