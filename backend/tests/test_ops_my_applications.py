"""[BACKEND] eval 23/8 K13/K14 (vai khách) — `ops_my_applications`: chủ hồ sơ → hồ sơ của họ,
KHÔNG cần biết mã application (khách không bao giờ biết APP0xx/L0xx).

FAIL gốc: `ops_app_get(application_id)` chỉ nhận mã → agent phải hỏi khách mã hồ sơ, khách không
biết → ngõ cụt, đóng app. Sửa: tool mới liệt kê TOÀN BỘ hồ sơ theo owner_id — nhưng owner_id
KHÔNG nhận từ agent cho ca KHÁCH (VỎ tự bơm từ phiên đăng nhập, `read_scope.py
OWNER_INJECT_TOOLS` — xem `inject_owner_arg`). "Agent không truyền được id thì không thể truyền
SAI id" — test bắt buộc 2 chiều team-lead yêu cầu: (1) khách gọi trống → ra đúng hồ sơ CỦA MÌNH,
(2) khách cố truyền owner_id người khác → VẪN bị ghi đè về owner_id CỦA MÌNH (không lộ hồ sơ
người khác) — VÀ ca bank truyền owner_id như tool khác, không bị đụng gì."""

from __future__ import annotations

import uuid

import psycopg2
from roles.operations.functions import ops_my_applications

from app.db.config import DATABASE_URL
from app.mount.mount_role import run_labpack_fn
from app.orch import registry

from .conftest import requires_db


def _real_conv(user_id: str) -> str:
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


def _cleanup(username: str, conv: str) -> None:
    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = True
    with conn.cursor() as cur:
        cur.execute("DELETE FROM conversations WHERE id::text=%s", (conv,))
        cur.execute("DELETE FROM users WHERE username=%s", (username,))
    conn.close()


def _call(args: dict) -> dict:
    known = {"owner_id"}
    return run_labpack_fn(
        ops_my_applications, "ops_my_applications", args, known, "owner_id(str)", apply_read_scope=True
    )


@requires_db
def test_direct_fn_owner_id_none_returns_bad_param():
    """Gọi thẳng hàm LAB (không qua mount) — owner_id rỗng → bad_param rõ ràng, không trả rỗng lặng lẽ."""
    out = ops_my_applications(None, owner_id=None)  # conn không cần chạm tới trước validate
    assert out["code"] == "bad_param"


@requires_db
def test_direct_fn_lists_applications_for_owner():
    """Gọi thẳng hàm LAB owner_id=C004 (seed baseline có APP01) — trả đúng hồ sơ, kèm nextAction/blockers."""
    from app.mount.pg_adapter import PGConnAdapter, acquire, release

    pg = acquire()
    ad = PGConnAdapter(pg)
    try:
        out = ops_my_applications(ad, owner_id="C004")
        pg.commit()
        assert out["found"] is True
        assert out["ownerId"] == "C004"
        assert out["ownerName"]
        app_ids = [a["applicationId"] for a in out["applications"]]
        assert "APP01" in app_ids
        app01 = next(a for a in out["applications"] if a["applicationId"] == "APP01")
        assert app01["nextAction"]  # server tính, không rỗng
        assert app01["productName"]  # eval 23/8 (1): tên gói dẫn đầu, không phải P0xx trần
    finally:
        ad.close_cursors()
        release(pg)


@requires_db
def test_customer_calls_empty_gets_own_applications():
    """Chiều 1 (team-lead bắt buộc): khách gọi TRỐNG (không truyền owner_id) → VỎ tự bơm, ra đúng
    hồ sơ CỦA MÌNH (C004, có APP01 trong seed baseline)."""
    u = "t9ops1_" + uuid.uuid4().hex[:6]
    _mk_customer(u, "C004")
    conv = _real_conv(u)
    registry.CTX_CONV.set(conv)
    try:
        out = _call({})  # KHÔNG truyền owner_id — đúng cách khách thật sẽ gọi
        assert out["found"] is True
        assert out["ownerId"] == "C004"
        app_ids = [a["applicationId"] for a in out["applications"]]
        assert "APP01" in app_ids
    finally:
        _cleanup(u, conv)


@requires_db
def test_customer_cannot_pass_other_owner_id_gets_own_data_anyway():
    """Chiều 2 (team-lead bắt buộc): khách C004 CỐ truyền owner_id='C027' (người khác, có APP02)
    → VỎ GHI ĐÈ về C004 — trả về hồ sơ CỦA MÌNH, KHÔNG PHẢI của C027. Không lộ hồ sơ người khác
    dù agent chủ động thử truyền sai."""
    u = "t9ops2_" + uuid.uuid4().hex[:6]
    _mk_customer(u, "C004")
    conv = _real_conv(u)
    registry.CTX_CONV.set(conv)
    try:
        out = _call({"owner_id": "C027"})  # cố truyền id người khác
        assert out["found"] is True
        assert out["ownerId"] == "C004", "PHẢI bị ghi đè về chủ phiên thật, KHÔNG PHẢI C027"
        app_ids = [a["applicationId"] for a in out["applications"]]
        assert "APP02" not in app_ids, "KHÔNG được lộ hồ sơ của C027"
    finally:
        _cleanup(u, conv)


@requires_db
def test_customer_without_profile_refused():
    """Khách CHƯA có hồ sơ (owner_id NULL) gọi trống → refuse (not_your_data), KHÔNG rơi vào
    fn LAB với owner_id=None (đã bịt cả 2 lớp: read_scope owner-NULL branch + fn tự validate)."""
    u = "t9ops3_" + uuid.uuid4().hex[:6]
    _mk_customer(u, None)
    conv = _real_conv(u)
    registry.CTX_CONV.set(conv)
    try:
        out = _call({})
        assert out.get("code") == "not_your_data"
    finally:
        _cleanup(u, conv)


@requires_db
def test_bank_session_passes_owner_id_through_unchanged():
    """Ca NGÂN HÀNG (admin) — owner_id đi NGUYÊN như agent truyền, không bị vỏ đụng, xem được
    hồ sơ của BẤT KỲ khách nào (khác ca khách — đúng 'hai cửa cùng chạy')."""
    conv = _real_conv("admin")
    registry.CTX_CONV.set(conv)
    try:
        out = _call({"owner_id": "C027"})
        assert out["found"] is True
        assert out["ownerId"] == "C027"
        app_ids = [a["applicationId"] for a in out["applications"]]
        assert "APP02" in app_ids
    finally:
        conn = psycopg2.connect(DATABASE_URL)
        conn.autocommit = True
        conn.cursor().execute("DELETE FROM conversations WHERE id::text=%s", (conv,))
        conn.close()


@requires_db
def test_bank_session_missing_owner_id_gets_clean_error_not_empty_result():
    """Ca NGÂN HÀNG quên truyền owner_id — KHÔNG bị vỏ bơm hộ (chỉ bơm cho ca khách) → fn LAB tự
    validate, trả bad_param rõ ràng, KHÔNG trả danh sách rỗng lặng lẽ (dễ hiểu nhầm 'không có hồ sơ')."""
    conv = _real_conv("admin")
    registry.CTX_CONV.set(conv)
    try:
        out = _call({})
        assert out.get("code") == "bad_param"
    finally:
        conn = psycopg2.connect(DATABASE_URL)
        conn.autocommit = True
        conn.cursor().execute("DELETE FROM conversations WHERE id::text=%s", (conv,))
        conn.close()
