"""[BACKEND] T18-2 (S18) — ghép `_case_findings_block` vào `_build_sub_options` (main_session.py).

2 case "ĐINH" architect nhấn mạnh:
(a) Legal thấy ĐÚNG số DSCR của Credit trong system_prompt — bằng chứng máy-kiểm-được đường ĐẨY
    hoạt động, không cần MAIN nhớ chép (D-52 lời-dặn ~27% → dữ kiện ~100%).
(b) Conv CHƯA có task nào xong (ca đầu tiên) → system_prompt BẰNG ĐÚNG `mount_role(role)[0]`
    byte-for-byte (assert `==`, không phải `startswith`) — lời hứa "0 đổi hành vi mặc định".

`tasks.conv_id` là TEXT tự do, không FK conversations (D-31) — không cần seed `conversations`.
"""

from __future__ import annotations

import json
import uuid

import psycopg2

from app.db.config import DATABASE_URL
from app.mount.mount_role import mount_role
from app.orch.main_session import _build_sub_options
from app.orch.store import Task

from .conftest import requires_db


def _mk_task(conv_id: str, role: str, title: str, status: str, result: dict | None) -> str:
    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = True
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO tasks (conv_id, role, title, status, result, queued_at, ended_at) "
                "VALUES (%s,%s,%s,%s,%s, now(), now()) RETURNING id::text",
                (conv_id, role, title, status, json.dumps(result) if result is not None else None),
            )
            return cur.fetchone()[0]
    finally:
        conn.close()


def _rm_tasks(conv_id: str) -> None:
    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = True
    with conn.cursor() as cur:
        cur.execute("DELETE FROM tasks WHERE conv_id=%s", (conv_id,))
    conn.close()


def _conv() -> str:
    return f"t18-2-{uuid.uuid4()}"


@requires_db
def test_a_legal_sub_sees_credit_dscr_in_system_prompt():
    """Ca CHÍNH XÁC architect chỉ định: credit done chứa 'DSCR 1.513' → build options cho sub
    legal (task KHÁC, cùng conv) → '1.513' PHẢI nằm trong system_prompt — Legal thấy số của
    Credit MÀ KHÔNG CẦN MAIN chép lại trong brief."""
    conv = _conv()
    _mk_task(conv, "credit", "Thẩm định C001", "done", {"text": "Kết quả: DSCR 1.513, đủ điều kiện vay."})
    legal_task = Task(id=str(uuid.uuid4()), conv_id=conv, role="legal", title="Kiểm pháp lý", status="running")
    try:
        options = _build_sub_options(legal_task)
        assert "1.513" in options.system_prompt, "Legal PHẢI thấy DSCR của Credit qua đường đẩy"
        assert "<case_findings>" in options.system_prompt
    finally:
        _rm_tasks(conv)


@requires_db
def test_b_conv_with_no_finished_task_system_prompt_byte_identical_to_mount_role():
    """Conv CHƯA có task nào xong → system_prompt BẰNG ĐÚNG mount_role(role)[0] — 0 đổi hành vi
    mặc định cho ca đầu tiên của MỌI conv (lời hứa T18-2, assert == không phải startswith)."""
    conv = _conv()
    task = Task(id=str(uuid.uuid4()), conv_id=conv, role="credit", title="Ca đầu tiên", status="running")
    try:
        options = _build_sub_options(task)
        expected_skill, _server, _allowed = mount_role("credit")
        assert options.system_prompt == expected_skill, "ca đầu tiên PHẢI giữ nguyên byte-for-byte"
    finally:
        _rm_tasks(conv)


@requires_db
def test_failed_credit_task_still_visible_to_legal_with_outcome_label():
    """Đối chứng nhỏ (không phải case bắt buộc, nhưng khẳng định luôn đường end-to-end cho
    outcome='failed' — không chỉ 'done'): credit failed vẫn xuất hiện trong system_prompt của
    legal, có nhãn [failed]."""
    conv = _conv()
    _mk_task(conv, "credit", "Thẩm định C002", "failed", {"reason": "owner_not_found"})
    legal_task = Task(id=str(uuid.uuid4()), conv_id=conv, role="legal", title="Kiểm pháp lý", status="running")
    try:
        options = _build_sub_options(legal_task)
        assert "[failed]" in options.system_prompt
        assert "owner_not_found" in options.system_prompt
    finally:
        _rm_tasks(conv)
