"""[BACKEND] T18-1 (S18) — `_case_findings_block()`: "SỔ CHUNG" giữa các phòng ban, đường ĐẨY
(không phải tool) bịt kênh trí nhớ trước đây chỉ đi qua MAIN (D-52 "chép nguyên văn" chỉ là lời
dặn, đo ~27%). Test theo đúng 7 case dispatch architect (plan_sprint_18.md §T18-1 Verification).

`tasks.conv_id` là TEXT tự do, KHÔNG FK conversations (D-31) — dùng conv_id giả (uuid string) là
đủ, không cần seed `conversations` thật.
"""

from __future__ import annotations

import json
import re
import uuid
from datetime import UTC, datetime, timedelta

import psycopg2
import psycopg2.extras

from app.db.config import DATABASE_URL
from app.orch.main_prompts import _BLOCK_CHARS, _PER_TASK_CHARS, _case_findings_block

from .conftest import requires_db

_UUID_RE = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")


def _mk_task(
    conv_id: str,
    role: str,
    title: str,
    status: str,
    result: dict | None,
    *,
    ended_at: datetime | None = None,
) -> str:
    """INSERT thẳng vào `tasks` (raw — không qua store async wrapper, test cần kiểm soát status/
    result/ended_at trực tiếp). Trả id (str, uuid text)."""
    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = True
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO tasks (conv_id, role, title, status, result, queued_at, ended_at) "
                "VALUES (%s,%s,%s,%s,%s, COALESCE(%s, now()), COALESCE(%s, now())) RETURNING id::text",
                (
                    conv_id,
                    role,
                    title,
                    status,
                    json.dumps(result) if result is not None else None,
                    ended_at,
                    ended_at,
                ),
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
    return f"t18-1-{uuid.uuid4()}"


# ── (a) conv chưa có task xong → "" ───────────────────────────────────────────


@requires_db
def test_a_conv_no_finished_task_returns_empty():
    conv = _conv()
    try:
        assert _case_findings_block(conv, None) == ""
    finally:
        _rm_tasks(conv)


# ── (b) 1 task done → có role + nội dung, KHÔNG có UUID nào (SPEC §15) ────────


@requires_db
def test_b_one_done_task_has_role_and_content_no_uuid():
    conv = _conv()
    tid = _mk_task(conv, "credit", "Thẩm định C001", "done", {"text": "DSCR đạt 1.513, đủ điều kiện."})
    try:
        block = _case_findings_block(conv, None)
        assert "credit" in block
        assert "DSCR đạt 1.513" in block
        assert not _UUID_RE.search(block), f"rò UUID vào prompt (SPEC §15 vi phạm): {block}"
        assert tid not in block  # tự kiểm thêm: id thật của chính task cũng không xuất hiện
        assert conv not in block  # conv_id (chuỗi tự do, không phải uuid) cũng không được rò
    finally:
        _rm_tasks(conv)


# ── (c) task đang-chạy (chính người gọi) bị loại qua exclude_task_id ──────────


@requires_db
def test_c_exclude_task_id_removes_own_task():
    conv = _conv()
    # seed 'done' (không phải 'running') để kiểm ĐÚNG cơ chế exclude_task_id — nếu chỉ dựa filter
    # status thì 'done' vẫn lọt; test này chứng minh exclude_task_id hoạt động ĐỘC LẬP với status.
    self_id = _mk_task(conv, "legal", "Ca đang gọi", "done", {"text": "MARKER_SELF_KHONG_DUOC_THAY"})
    other_id = _mk_task(conv, "credit", "Ca khác", "done", {"text": "MARKER_OTHER_PHAI_THAY"})
    try:
        block = _case_findings_block(conv, exclude_task_id=self_id)
        assert "MARKER_SELF_KHONG_DUOC_THAY" not in block
        assert "MARKER_OTHER_PHAI_THAY" in block
        assert other_id not in block  # vẫn không rò id dù included
    finally:
        _rm_tasks(conv)


# ── (d) task failed vẫn xuất hiện, có nhãn outcome ────────────────────────────


@requires_db
def test_d_failed_task_appears_with_outcome_label():
    conv = _conv()
    _mk_task(conv, "operations", "Giải ngân L001", "failed", {"reason": "application_not_found"})
    try:
        block = _case_findings_block(conv, None)
        assert "operations" in block
        assert "[failed]" in block, f"nhãn outcome PHẢI hiện — biết phòng trước đã thử/hỏng: {block}"
        assert "application_not_found" in block  # reason là nội dung có nghĩa của ca failed
    finally:
        _rm_tasks(conv)


# ── (e) result 5000 ký tự → cắt còn ≤1500 + '…[cắt bớt]' ──────────────────────


@requires_db
def test_e_long_result_truncated_per_task_budget():
    conv = _conv()
    _mk_task(conv, "credit", "Ca dài", "done", {"text": "A" * 5000})
    try:
        block = _case_findings_block(conv, None)
        assert "…[cắt bớt]" in block
        # nội dung phần "A" trong block PHẢI ≤ _PER_TASK_CHARS (không tính header/marker khác)
        a_run = re.search(r"A+", block)
        assert a_run is not None
        assert len(a_run.group(0)) <= _PER_TASK_CHARS, f"cắt tầng-1 không đúng ngân sách: {len(a_run.group(0))}"
    finally:
        _rm_tasks(conv)


# ── (f) 10 task → tổng ≤ ngân sách, giữ MỚI NHẤT, có dòng '[đã lược N …]' ─────


@requires_db
def test_f_ten_tasks_budget_drops_oldest_keeps_newest():
    conv = _conv()
    base = datetime.now(UTC)
    per_task_len = 900  # 10 × (~900+overhead) > _BLOCK_CHARS=8000 → chắc chắn phải lược
    try:
        for i in range(10):
            _mk_task(
                conv,
                "credit",
                f"Task {i}",
                "done",
                {"text": f"MARKER_{i}_" + "X" * per_task_len},
                ended_at=base + timedelta(seconds=i),
            )
        block = _case_findings_block(conv, None)
        assert "MARKER_9_" in block, "task MỚI NHẤT (i=9) PHẢI được giữ"
        assert "MARKER_0_" not in block, "task CŨ NHẤT (i=0) PHẢI bị lược trước"
        assert re.search(r"\[đã lược \d+ kết quả cũ hơn\]", block), f"thiếu dòng khai báo lược bớt: {block}"
        # sanity: tổng chiều dài không phình vô hạn (cho phép overhead thẻ/intro/dòng lược nhỏ)
        assert len(block) < _BLOCK_CHARS + 1000
    finally:
        _rm_tasks(conv)


# ── (g) store lỗi → fail-open tuyệt đối, trả "" không raise ───────────────────


def test_g_store_error_fails_open_returns_empty(monkeypatch):
    import app.orch.store as store_mod

    def _boom(conv_id):
        raise RuntimeError("DB chết đột ngột")

    monkeypatch.setattr(store_mod, "_list_tasks_sync", _boom)
    # gọi qua module main_prompts — import bên trong hàm là `from app.orch.store import
    # _list_tasks_sync` (lazy) nên patch trên module store vẫn có hiệu lực (resolve lúc gọi).
    block = _case_findings_block("bat-ky-conv-nao", None)
    assert block == ""
