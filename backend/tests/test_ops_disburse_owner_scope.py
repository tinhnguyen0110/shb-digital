"""[BACKEND] D-91 — owner-scope cho MỌI tool gated (architect dispatch task ①, nối đuôi D-90 fix
verdict args — HAI FIX PHẢI ĐI CÙNG NHAU, xem gated.py comment tại GATED_WHITELIST).

`gated()` bỏ qua hoàn toàn `run_labpack_fn` → `read_scope_refusal` KHÔNG BAO GIỜ chạy cho tool
gated. Guard duy nhất là `cross_owner_refusal` — TRƯỚC đây chỉ áp `if action == "disburse"` →
`ops_disburse` đi thẳng qua, khách A có thể đòi giải ngân hồ sơ khách B (lý do hoãn "bảng
applications chưa tồn tại T12-2" đã hết hiệu lực). Sửa: generalize qua bảng khai báo
`OWNER_SOURCE` (disburse_guard.py) — mọi action trong GATED_WHITELIST BẮT BUỘC có 1 dòng, test
#6 dưới chặn máy nếu quên khai khi thêm tool gated mới.
"""

from __future__ import annotations

import json
import uuid

import psycopg2
import psycopg2.extras
import pytest

from app.db.config import DATABASE_URL
from app.orch import registry
from app.orch.disburse_guard import OWNER_SOURCE, cross_owner_refusal
from app.orch.gated import GATED_WHITELIST, gated

from .conftest import requires_db, requires_test_db


def _payload(env: dict) -> dict:
    return json.loads(env["content"][0]["text"])


def _mk_customer(username: str, owner_id: str | None) -> None:
    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = True
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO users (username, pass_hash, role, owner_id) VALUES (%s,'x','customer',%s) "
            "ON CONFLICT (username) DO UPDATE SET owner_id=EXCLUDED.owner_id",
            (username, owner_id),
        )
    conn.close()


def _real_conv(user_id: str) -> str:
    """Conversation ROW THẬT (creator = user_id) — guard JOIN conversations.user_id → users →
    cần row thật (conv_id giả → JOIN no-op → guard coi như bank/pass → false-green)."""
    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = True
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO conversations (user_id, title, status, created_at) "
                "VALUES (%s,'t','idle',now()) RETURNING id::text",
                (user_id,),
            )
            return cur.fetchone()[0]
    finally:
        conn.close()


def _cleanup(username: str, conv: str) -> None:
    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = True
    with conn.cursor() as cur:
        cur.execute("DELETE FROM approvals WHERE conv_id=%s", (conv,))
        cur.execute("DELETE FROM conversations WHERE id::text=%s", (conv,))
        cur.execute("DELETE FROM users WHERE username=%s", (username,))
    conn.close()


def _mk_app(app_id: str, owner_id: str, *, amount: int = 2_500_000_000) -> None:
    """amount mặc định TẦNG-3 (>2e9, auto_approve_max seed=2e9) — test owner-scope kiểm GUARD
    (trước 4-step), KHÔNG kiểm tầng verdict-matrix (đã có test_verdict_brake_t73.py riêng); tầng-3
    ép human ổn định, tránh nhiễu auto-path (xem D-90 note trong test_ops_disburse_gated_t123b.py
    cho lý do đầy đủ)."""
    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = True
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO applications (id, owner_id, product_id, loan_amount_vnd, loan_type, status, "
            "credit_ok, legal_ok, human_approval, created_at) "
            "VALUES (%s,%s,'P1',%s,'consumer','ready_to_disburse',1,1,'not_required',now()::text) "
            "ON CONFLICT (id) DO UPDATE SET owner_id=EXCLUDED.owner_id, loan_amount_vnd=EXCLUDED.loan_amount_vnd",
            (app_id, owner_id, amount),
        )
    conn.close()


def _rm_app(app_id: str) -> None:
    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = True
    with conn.cursor() as cur:
        cur.execute("DELETE FROM disbursements WHERE application_id=%s", (app_id,))
        cur.execute("DELETE FROM applications WHERE id=%s", (app_id,))
    conn.close()


# ── 1. Chiều tấn công: khách A đòi giải ngân hồ sơ khách B ───────────────────


@requires_test_db
@pytest.mark.asyncio
async def test_customer_a_blocked_from_disbursing_customer_b_application():
    ua = "t9owna_" + uuid.uuid4().hex[:6]
    owner_a, owner_b = "C9A" + uuid.uuid4().hex[:4], "C9B" + uuid.uuid4().hex[:4]
    _mk_customer(ua, owner_a)
    app_b = "APPB" + uuid.uuid4().hex[:6]
    _mk_app(app_b, owner_b)
    conv = _real_conv(ua)
    registry.CTX_CONV.set(conv)
    registry.CTX_TASK.set("")
    h = gated("ops_disburse", None)
    args = {"application_id": app_b, "amount_vnd": 2_500_000_000}
    try:
        out = _payload(await h(args))
        assert out.get("code") == "not_your_application", f"phải bị chặn: {out}"
        conn = psycopg2.connect(DATABASE_URL)
        with conn.cursor() as cur:
            cur.execute("SELECT count(*) FROM approvals WHERE conv_id=%s", (conv,))
            assert cur.fetchone()[0] == 0, "guard chặn TRƯỚC 4-step — KHÔNG được tạo phiếu"
            cur.execute("SELECT count(*) FROM disbursements WHERE application_id=%s", (app_b,))
            assert cur.fetchone()[0] == 0, "guard chặn TRƯỚC 4-step — KHÔNG được ghi disbursement"
        conn.close()
    finally:
        _rm_app(app_b)
        _cleanup(ua, conv)


# ── 2. Chiều hợp lệ: khách thao tác đúng hồ sơ của mình ──────────────────────


@requires_test_db
@pytest.mark.asyncio
async def test_customer_disburse_own_application_not_blocked_by_guard():
    u = "t9ownok_" + uuid.uuid4().hex[:6]
    owner = "C9O" + uuid.uuid4().hex[:4]
    _mk_customer(u, owner)
    app_id = "APPO" + uuid.uuid4().hex[:6]
    _mk_app(app_id, owner)
    conv = _real_conv(u)
    registry.CTX_CONV.set(conv)
    registry.CTX_TASK.set("")
    h = gated("ops_disburse", None)
    args = {"application_id": app_id, "amount_vnd": 2_500_000_000}
    try:
        out = _payload(await h(args))
        assert out.get("code") != "not_your_application", f"guard KHÔNG được chặn hồ sơ của chính mình: {out}"
        # guard qua → đi tiếp vào nhánh phanh bình thường (tầng-3 → human/pending)
        assert out.get("code") == "approval_required"
    finally:
        _rm_app(app_id)
        _cleanup(u, conv)


# ── 3. Ca bank: qua guard mọi hồ sơ (0 đổi hành vi) ───────────────────────────


@requires_test_db
@pytest.mark.asyncio
async def test_bank_disburse_any_application_not_blocked_by_guard():
    owner = "C9BK" + uuid.uuid4().hex[:4]
    app_id = "APPBK" + uuid.uuid4().hex[:6]
    _mk_app(app_id, owner)
    conv = _real_conv("admin")
    registry.CTX_CONV.set(conv)
    registry.CTX_TASK.set("")
    h = gated("ops_disburse", None)
    args = {"application_id": app_id, "amount_vnd": 2_500_000_000}
    try:
        out = _payload(await h(args))
        assert out.get("code") != "not_your_application", f"bank PHẢI qua guard mọi hồ sơ: {out}"
    finally:
        _rm_app(app_id)
        conn = psycopg2.connect(DATABASE_URL)
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute("DELETE FROM approvals WHERE conv_id=%s", (conv,))
            cur.execute("DELETE FROM conversations WHERE id::text=%s", (conv,))
        conn.close()


# ── 4. Khách CHƯA có hồ sơ (owner_id NULL) → refuse ───────────────────────────


@requires_test_db
@pytest.mark.asyncio
async def test_customer_without_profile_refused():
    u = "t9noprof_" + uuid.uuid4().hex[:6]
    _mk_customer(u, None)
    conv = _real_conv(u)
    registry.CTX_CONV.set(conv)
    registry.CTX_TASK.set("")
    h = gated("ops_disburse", None)
    args = {"application_id": "ANY", "amount_vnd": 2_500_000_000}
    try:
        out = _payload(await h(args))
        assert out.get("code") == "not_your_application"
    finally:
        _cleanup(u, conv)


# ── 5. application_id không tồn tại, ca khách → refuse fail-closed ───────────


@requires_test_db
@pytest.mark.asyncio
async def test_customer_application_not_found_refused_fail_closed():
    u = "t9nx_" + uuid.uuid4().hex[:6]
    owner = "C9NX" + uuid.uuid4().hex[:4]
    _mk_customer(u, owner)
    conv = _real_conv(u)
    registry.CTX_CONV.set(conv)
    registry.CTX_TASK.set("")
    h = gated("ops_disburse", None)
    args = {"application_id": "APP-NOEXIST-" + uuid.uuid4().hex[:6], "amount_vnd": 2_500_000_000}
    try:
        out = _payload(await h(args))
        assert out.get("code") == "not_your_application", "không tồn tại KHÔNG ĐƯỢC 'cho qua'"
    finally:
        _cleanup(u, conv)


# ── 6. CHỐNG TÁI PHÁT: mọi tool gated PHẢI khai owner-source ─────────────────


def test_owner_source_covers_gated_whitelist():
    """LÝ DO test này tồn tại: lỗ hổng đã xảy ra CHÍNH XÁC vì `cross_owner_refusal` cũ chỉ áp
    `if action == "disburse"` — thêm `ops_disburse` vào GATED_WHITELIST (T12-3) mà KHÔNG thêm 1
    dòng owner-scope tương ứng → tool mới đi thẳng qua guard, không ai kiểm owner, 1 tháng không
    ai biết. Generalize qua OWNER_SOURCE (khai báo, không phải `if` rải rác) biến lỗ hổng loại này
    thành LỖI TEST MÁY BẮT ĐƯỢC thay vì trông chờ người nhớ — tool gated thứ ba mà quên khai dòng
    OWNER_SOURCE tương ứng sẽ làm assert dưới đây ĐỎ NGAY, trước khi kịp ship."""
    missing = set(GATED_WHITELIST) - set(OWNER_SOURCE)
    assert not missing, f"tool gated thiếu khai OWNER_SOURCE (owner-scope KHÔNG áp được): {missing}"


# ── 7. Đối chứng: đường `disburse`/loans cũ KHÔNG đổi sau generalize ─────────


@requires_db
def test_old_disburse_loan_path_still_not_your_loan():
    """Lặp lại đúng repro `test_cross_owner_guard_t94.py::test_cross_owner_customer_refused`
    (C901 đòi giải ngân L007/owner=B001) nhưng gọi qua chữ ký MỚI (action, args) — khoá tương
    thích ngược của guard: generalize cho `ops_disburse` KHÔNG được đổi code trả về của đường
    `disburse`/loans cũ (vẫn `not_your_loan`, KHÔNG lẫn sang `not_your_application` — 2 payload
    tách theo bảng nguồn, xem disburse_guard.py `_refusal_for`)."""
    u = "t9oldloan_" + uuid.uuid4().hex[:6]
    _mk_customer(u, "C901")
    conv = _real_conv(u)
    try:
        conn = psycopg2.connect(DATABASE_URL)
        try:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                r = cross_owner_refusal(cur, conv, "disburse", {"loan_id": "L007"})  # L007 owner=B001 ≠ C901
        finally:
            conn.close()
        assert r is not None and r["code"] == "not_your_loan", f"đường loans cũ phải giữ not_your_loan: {r}"
    finally:
        _cleanup(u, conv)
