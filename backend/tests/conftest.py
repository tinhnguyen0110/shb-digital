"""Fixtures chung — kết nối PG seed thật. Skip nếu DB không sẵn.

TÁCH DB TEST (luật vận hành → code): test chạy DB RIÊNG (TEST_DATABASE_URL, mặc định `shb_test`)
để KHÔNG bơm rác vào queue/Control Tower DB demo. Override env `DATABASE_URL=<test-db>` NGAY ĐẦU
file — TRƯỚC bất kỳ `from app.db.config import` (config đọc env lúc import) → cả app-under-test +
test conn dùng test-db trong phiên test. env TEST_DATABASE_URL không set → dùng DB chính (dev
nhanh) + WARNING (tránh bơm rác demo mà không biết).

LUẬT TEST PHÁ HOẠI = ENV-GATED (T7-4 rider — sự cố thật: test reset_demo wipe DEMO DB khi tester
quên TEST_DATABASE_URL, warning KHÔNG đủ chặn). Mọi test GỌI reset_demo / TRUNCATE / xoá runtime
trên DATABASE_URL PHẢI mang `@requires_test_db` (skip cứng khi thiếu TEST_DATABASE_URL) — KHÔNG
BAO GIỜ chạy trên DB chính kể cả có warning. Test chỉ SEED thêm row (assessments) rồi tự dọn thì
`@requires_db` đủ; test WIPE/reset toàn bộ = `@requires_test_db`.

LUẬT TEST KHÔNG PHỤ THUỘC SECRET THẬT (T11-1 CI — sự cố thật: test_conv_provider_env_keyed FAIL
trên CI vì .env gitignored không có key zai). Test cần key provider/SMTP chỉ để kiểm SHAPE (env
inject, không gọi API) → `monkeypatch.setenv("zai"/"WRAP_API_KEY", "dummy")` (reload đọc os.environ
merge-over .env). Test NÀO thật sự gọi API bằng key → env-gate skip như live-SDK (RUN_LIVE_SDK).
Local-mirror phải mirror cả SỰ VẮNG MẶT secret: verify bằng `mv .env /tmp && pytest && mv lại`.
"""

from __future__ import annotations

import asyncio
import os
import warnings
from typing import Any

# ⚠️ PHẢI set env TRƯỚC mọi app import (config.py đọc os.environ lúc import module).
_TEST_DB = os.environ.get("TEST_DATABASE_URL")
if _TEST_DB:
    os.environ["DATABASE_URL"] = _TEST_DB  # test conn + app-under-test → test-db
else:
    warnings.warn(
        "TEST_DATABASE_URL không set — test chạy trên DB CHÍNH (bơm rác vào queue/Tower demo). "
        "Set TEST_DATABASE_URL=postgresql://shb:shb@localhost:5432/shb_test để tách.",
        stacklevel=2,
    )

import psycopg2  # noqa: E402
import pytest  # noqa: E402
from httpx import AsyncClient  # noqa: E402

from app.db.config import DATABASE_URL  # noqa: E402 — sau khi override env ở trên


def _db_ready() -> bool:
    """True nếu PG chạy + đã seed (assumptions có dòng). Tránh test đỏ oan khi quên up db/seed."""
    try:
        conn = psycopg2.connect(DATABASE_URL, connect_timeout=2)
    except psycopg2.Error:
        return False
    try:
        cur = conn.cursor()
        # seed đủ = nghiệp vụ (assumptions) VÀ users (auth) — half-setup (nghiệp vụ có, users thiếu →
        # login 401 oan) → coi CHƯA sẵn để _ensure_test_db seed_users lại (edge tách-DB test).
        cur.execute("SELECT (SELECT count(*) FROM assumptions), (SELECT count(*) FROM users)")
        n_assum, n_users = cur.fetchone()
        cur.close()
        return n_assum > 0 and n_users > 0
    except psycopg2.Error:
        return False
    finally:
        conn.close()


def _alembic_rev() -> str | None:
    """Rev alembic hiện tại của TEST-db. `None` = chưa có bảng `alembic_version` (DB mới tinh) hoặc
    không đọc được — cả hai đều không phải lỗi ở đây, chỉ là "chưa biết"."""
    if not _TEST_DB:
        return None
    try:
        conn = psycopg2.connect(_TEST_DB, connect_timeout=2)
    except psycopg2.Error:
        return None
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT version_num FROM alembic_version")
            row = cur.fetchone()
            return row[0] if row else None
    except psycopg2.Error:
        return None
    finally:
        conn.close()


def _announce_migrate(before: str | None, after: str | None, proc: Any) -> None:
    """Nói ra khi auto-migrate ĐỔI trạng thái DB, và kêu to khi nó HỎNG. Rev không đổi → im lặng.

    Dùng `warnings.warn` (không phải `print`) vì pytest luôn gom warning vào mục tổng kết cuối —
    `print` ở mức module lúc collection dễ bị nuốt tuỳ chế độ capture, mà thứ này im lặng một lần
    nữa thì đúng là tái phạm chính lỗi đang sửa. Cùng cơ chế với warning TEST_DATABASE_URL sẵn có
    ở đầu file (một idiom, không phát minh cái thứ hai)."""
    if proc is not None and getattr(proc, "returncode", 0) != 0:
        tail = (getattr(proc, "stderr", "") or "").strip().splitlines()[-3:]
        warnings.warn(
            f"[conftest] alembic upgrade head THẤT BẠI trên test-db (rev vẫn {before}) — "
            f"test sẽ chạy trên lược đồ CŨ, kỳ vọng sai từ đây trở đi. stderr: {' | '.join(tail)}",
            stacklevel=2,
        )
        return
    if before != after:
        warnings.warn(
            f"[conftest] alembic upgrade head → test-db: rev {before} → {after} "
            "(DDL tự động, không phải do người gõ lệnh — xem D-141)",
            stacklevel=2,
        )


def _ensure_test_db() -> None:
    """Auto-setup test-db (CHỈ khi TEST_DATABASE_URL set): CREATE DATABASE (nếu thiếu, lần đầu) →
    LUÔN alembic upgrade head → seed (CHỈ khi CHƯA seed). KHÔNG đụng DB chính (chỉ chạy khi có
    TEST_DATABASE_URL riêng).

    BÀY BẪY đã ăn (T19-1, 24/8 — migration mới KHÔNG BAO GIỜ được áp): bản CŨ gate CẢ migrate lẫn
    seed sau `_db_ready()` — test-db seed sẵn từ sprint TRƯỚC (assumptions+users có dữ liệu) khiến
    hàm return sớm mãi mãi, migration MỚI của sprint SAU (bảng/cột mới, vd otp_challenges T19-1)
    không bao giờ chạy trên test-db; lần đầu chạy `uv run pytest` gặp thẳng `UndefinedTable`, phải
    fix tay `DATABASE_URL=<test> uv run alembic upgrade head` một lần. Fix: TÁCH 2 việc — seed chỉ
    chạy khi thiếu (như cũ, tránh phá dữ liệu curated), nhưng migrate LUÔN chạy (idempotent, no-op
    nếu đã ở head) bất kể `_db_ready()`."""
    if not _TEST_DB:
        return
    was_ready = _db_ready()
    import re
    import subprocess

    if not was_ready:
        # CREATE DATABASE <test> nếu chưa có — connect tới db 'postgres' (admin), tách tên db test.
        m = re.match(r"(postgresql://[^/]+)/(\w+)", _TEST_DB)
        if m:
            base, dbname = m.group(1), m.group(2)
            try:
                admin = psycopg2.connect(f"{base}/postgres", connect_timeout=2)
                admin.autocommit = True
                with admin.cursor() as cur:
                    cur.execute("SELECT 1 FROM pg_database WHERE datname=%s", (dbname,))
                    if not cur.fetchone():
                        cur.execute(f'CREATE DATABASE "{dbname}"')
                admin.close()
            except psycopg2.Error:
                return  # không tạo được (quyền/conn) → _db_ready vẫn False → test skip với reason
    # migrate head — LUÔN chạy (idempotent), kể cả khi test-db đã seed từ sprint trước (was_ready).
    env = {**os.environ, "DATABASE_URL": _TEST_DB}
    # T25-2 (thi hành D-141): KHÔNG còn nuốt im lặng. Trước đây `capture_output=True, check=False`
    # khiến việc auto-migrate — MỘT THAO TÁC DDL trên DB dùng chung — không để lại dấu vết nào, và
    # migrate THẤT BẠI cũng im như migrate thành công. Hậu quả THẬT (24/8): backend-2 chạy một bài
    # test thuần-đọc-markdown, conftest lặng lẽ migrate `shb_test`, rồi khai với lead là "tao chưa
    # chạy DDL nào" — khai sai NGAY TÌNH, phải dựng thí nghiệm 4 bước mới truy ra. "Cái im lặng mới
    # là thứ làm khai sai, không phải cái tự động."
    # Vẫn GIỮ `capture_output` (không xả log alembic vào mọi lần chạy test) — chỉ đổi thành: nói
    # đúng MỘT dòng khi rev THỰC SỰ đổi, và kêu to khi hỏng. Rev không đổi → im (khỏi nhiễu).
    rev_before = _alembic_rev()
    proc = subprocess.run(
        ["uv", "run", "alembic", "upgrade", "head"], env=env, check=False, capture_output=True, text=True
    )
    _announce_migrate(rev_before, _alembic_rev(), proc)
    if was_ready:
        return  # đã có data nghiệp vụ + users — chỉ thiếu migrate (vừa chạy ở trên), không seed lại
    subprocess.run(["uv", "run", "python", "-m", "app.db.seed_from_lab"], env=env, check=False, capture_output=True)
    # seed users (admin/user) — test authz/login CẦN (thiếu → login 401 thay verdict thật).
    subprocess.run(["uv", "run", "python", "-m", "app.db.seed_users"], env=env, check=False, capture_output=True)


_ensure_test_db()  # session-setup 1 lần lúc load conftest (sau override env, trước collection).


requires_db = pytest.mark.skipif(
    not _db_ready(),
    reason="PG chưa sẵn/chưa seed — `docker compose up -d db` + "
    "`uv run alembic upgrade head` + `uv run python -m app.db.seed_from_lab` "
    "(hoặc set TEST_DATABASE_URL để auto-setup test-db riêng)",
)

# GATE PHÁ HOẠI (T7-4 rider): test WIPE/reset toàn bộ (reset_demo, TRUNCATE runtime) → SKIP CỨNG
# khi thiếu TEST_DATABASE_URL — chặn wipe nhầm DB chính dù DB chính đang seeded (requires_db pass).
# Chồng requires_db: phải CÓ test-db riêng VÀ db sẵn. Warning không đủ — người quên env vẫn bị chặn.
requires_test_db = pytest.mark.skipif(
    not _TEST_DB or not _db_ready(),
    reason="TEST PHÁ HOẠI (reset/wipe) — CHỈ chạy khi TEST_DATABASE_URL set (test-db riêng). "
    "Không set → skip để KHÔNG wipe DB chính. Set TEST_DATABASE_URL=postgresql://shb:shb@localhost:5432/shb_test.",
)


def _embed_ready() -> bool:
    """sentence-transformers + pyvi + numpy có sẵn? (T12-2 embed extra — optional group)."""
    import importlib.util

    return all(importlib.util.find_spec(m) is not None for m in ("sentence_transformers", "pyvi", "numpy"))


# T12-2 (D-68): test SEMANTIC notes_search cần model bkai (embed extra). Máy không cài group embed
# (torch nặng — CI/deploy mặc định bỏ) → SKIP, KHÔNG fail. Dispatch cho phép gate "máy build lâu".
requires_embed = pytest.mark.skipif(
    not _embed_ready(),
    reason="Embed lib (sentence-transformers/pyvi) chưa cài — `uv sync --extra embed`. "
    "notes_search semantic cần model bkai CPU; wiki/graph/exposure KHÔNG cần.",
)


@pytest.fixture
def pg_conn():
    """1 psycopg2 conn tươi mỗi test; rollback + close cuối test."""
    conn = psycopg2.connect(DATABASE_URL)
    yield conn
    conn.rollback()
    conn.close()


@pytest.fixture(autouse=True)
def _reset_orch_registry():
    """Reset state điều phối in-process giữa các test (tránh leak (conv,role)/slot/queue).
    No-op nếu app.orch chưa hạ cánh."""
    try:
        from app.orch import registry
    except ImportError:
        yield
        return
    registry.reset_all()
    yield
    registry.reset_all()


async def wait_for_conversation_idle(client: AsyncClient, conv_id: str, timeout_s: float = 90.0) -> None:
    """DEDUPE (S4 cuối sprint — 3 bản copy-paste khác nhau ở test_gate_s3_e2e_tester.py,
    test_gate_s4_loop_bound_tester.py, test_gate_s4_audit_tester.py → gộp 1 bản đúng duy nhất,
    chuẩn PROD "không copy-paste logic" áp cả test).

    BÀI HỌC (tester, gate T4-1 — lần chạy đầu FAIL oan): conversation KHỞI TẠO với status='idle'
    MẶC ĐỊNH (store.py _create_conversation_sync) — POST /chat set 'running' bất đồng bộ, có
    khoảng hở giữa 202 response và DB thực sự chuyển 'running'. Poll ngay lập tức có thể đọc
    trúng 'idle' CŨ (chưa từng chạy) rồi trả về SỚM SAI, coi như đã xong khi thực ra còn chưa bắt
    đầu. Fix: đợi thấy 'running' TRƯỚC (xác nhận turn đã thực sự bắt đầu) rồi mới coi 'idle' sau
    đó là ĐÃ XONG."""
    elapsed = 0.0
    interval = 3.0
    seen_running = False
    while elapsed < timeout_s:
        r = await client.get(f"/api/conversations/{conv_id}")
        status = r.json()["conversation"]["status"]
        if status == "running":
            seen_running = True
        elif status == "idle" and seen_running:
            return
        await asyncio.sleep(interval)
        elapsed += interval
    pytest.fail(
        f"conversation KHÔNG về idle-sau-running sau {timeout_s}s (conv_id={conv_id}, "
        f"seen_running={seen_running} — False nghĩa là chưa từng thấy turn thực sự chạy)"
    )
