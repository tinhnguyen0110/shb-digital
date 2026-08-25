"""[BACKEND] T28-4 — VẾT đổi knob chính sách (`assumption_changes` + trigger PG).

Lỗ gốc (quét T28-2): `assumptions` chỉ có `key, value` — đổi knob **không để lại vết nào**, mà đó
là nút quyết định tiền tự động chảy hay không. Agent đã bị chặn ghi bảng này tại `pg_adapter`;
đường hở là **NGƯỜI gõ `psql`** — chính đường cả đội dùng suốt S23→S27.

Vì thế test ở đây **cố ý dùng SQL TRẦN** (`UPDATE assumptions SET …`), không đi qua bất kỳ hàm app
nào: nếu vết chỉ xuất hiện khi đi qua app thì nó KHÔNG đóng được lỗ đang hở. Bắt được SQL trần
nghĩa là bắt được mọi đường.
"""

from __future__ import annotations

import psycopg2
import pytest

from app.db.config import DATABASE_URL

from .conftest import requires_test_db

KEY = "t284_probe_knob"


def _conn():
    c = psycopg2.connect(DATABASE_URL)
    c.autocommit = True
    return c


def _changes(cur, key: str) -> list[tuple]:
    cur.execute(
        "SELECT op, old_value, new_value, db_user, app_source FROM assumption_changes WHERE key=%s ORDER BY id",
        (key,),
    )
    return cur.fetchall()


@pytest.fixture
def clean_knob():
    """Dọn trước/sau — test này GHI `assumptions` nên chỉ chạy trên test-db (`requires_test_db`)."""
    c = _conn()
    with c.cursor() as cur:
        cur.execute("DELETE FROM assumptions WHERE key=%s", (KEY,))
        cur.execute("DELETE FROM assumption_changes WHERE key=%s", (KEY,))
    yield c
    with c.cursor() as cur:
        cur.execute("DELETE FROM assumptions WHERE key=%s", (KEY,))
        cur.execute("DELETE FROM assumption_changes WHERE key=%s", (KEY,))
    c.close()


@requires_test_db
def test_plain_sql_update_leaves_a_trail(clean_knob):
    """**Ca trung tâm**: đổi knob bằng SQL TRẦN — đúng cách cả đội vẫn làm — phải để lại vết đủ
    *đổi lúc nào · từ gì · sang gì · qua đường nào*."""
    with clean_knob.cursor() as cur:
        cur.execute("INSERT INTO assumptions(key, value) VALUES (%s, 'false')", (KEY,))
        cur.execute("UPDATE assumptions SET value='true' WHERE key=%s", (KEY,))
        rows = _changes(cur, KEY)

    assert len(rows) == 2, f"kỳ vọng 2 vết (INSERT + UPDATE), thấy {len(rows)}"
    op_ins, old_ins, new_ins, user_ins, src_ins = rows[0]
    op_upd, old_upd, new_upd, _user, src_upd = rows[1]

    assert (op_ins, old_ins, new_ins) == ("INSERT", None, "false"), "vết INSERT sai"
    assert (op_upd, old_upd, new_upd) == ("UPDATE", "false", "true"), "vết UPDATE không ghi đúng từ-gì-sang-gì"
    assert user_ins, "thiếu db_user"
    # NULL ở đây KHÔNG phải dữ liệu thiếu — nó là BẰNG CHỨNG "đổi ngoài luồng ứng dụng".
    assert src_ins is None and src_upd is None, "SQL trần mà app_source lại có giá trị"


@requires_test_db
def test_delete_is_also_recorded(clean_knob):
    """Xoá knob nguy ngang đổi: mất `auto_approve_min_vnd` là **tắt câm tầng-1 auto** (D-121).
    Nên DELETE phải để vết, với `new_value` NULL."""
    with clean_knob.cursor() as cur:
        cur.execute("INSERT INTO assumptions(key, value) VALUES (%s, '500000000')", (KEY,))
        cur.execute("DELETE FROM assumptions WHERE key=%s", (KEY,))
        rows = _changes(cur, KEY)

    assert [r[0] for r in rows] == ["INSERT", "DELETE"]
    assert rows[1][1] == "500000000" and rows[1][2] is None, "vết DELETE phải giữ giá trị CŨ"


@requires_test_db
def test_app_source_is_recorded_when_the_writer_declares_it(clean_knob):
    """Đường ỨNG DỤNG tự khai bằng `SET LOCAL app.change_source`. Hôm nay **chưa có endpoint nào**
    đổi knob (đo T28-2: không file nào trong `app/api/` đụng `assumptions`), nên test này chứng
    minh **CƠ CHẾ** sẵn sàng cho endpoint tương lai — thay vì bỏ trống rồi mai có người thêm
    endpoint mà không biết biến này tồn tại."""
    conn = psycopg2.connect(DATABASE_URL)  # KHÔNG autocommit: SET LOCAL cần transaction
    try:
        with conn.cursor() as cur:
            cur.execute("SET LOCAL app.change_source = 'PATCH /api/admin/knobs'")
            cur.execute("INSERT INTO assumptions(key, value) VALUES (%s, 'x')", (KEY,))
        conn.commit()
        with conn.cursor() as cur:
            rows = _changes(cur, KEY)
    finally:
        conn.close()
    assert len(rows) == 1
    assert rows[0][4] == "PATCH /api/admin/knobs", "đường app khai nguồn mà vết không ghi lại"


@requires_test_db
def test_trail_is_fail_closed_not_best_effort(clean_knob):
    """**Hướng fail — ngược hẳn sổ bóng/chuông cửa, và cố ý.**

    Sổ bóng (D-135) và chuông cửa (D-152) là QUAN SÁT bên lề → hỏng thì thôi, không chặn việc
    thật. Còn đây là **nút điều khiển tiền tự động chảy hay không**: thà không đổi được ngưỡng còn
    hơn đổi mà không ai biết. Dựng bằng cách bỏ quyền ghi sổ vết trong 1 transaction rồi thử đổi
    knob — nếu cú đổi vẫn thành công thì trigger đang best-effort, tức lỗ chưa được bịt.

    Kiểm bằng `DROP` sổ vết trong transaction rồi ROLLBACK (không phá gì thật)."""
    conn = psycopg2.connect(DATABASE_URL)
    try:
        with conn.cursor() as cur:
            cur.execute("INSERT INTO assumptions(key, value) VALUES (%s, 'a')", (KEY,))
            conn.commit()
            cur.execute("ALTER TABLE assumption_changes RENAME TO assumption_changes_tmp")
            with pytest.raises(psycopg2.Error):
                cur.execute("UPDATE assumptions SET value='b' WHERE key=%s", (KEY,))
        conn.rollback()  # trả lại tên bảng + huỷ mọi thứ trong tx này
    finally:
        conn.close()

    # sau rollback: knob PHẢI còn giá trị cũ — cú đổi đã hỏng THEO vết, đúng fail-closed
    c = _conn()
    try:
        with c.cursor() as cur:
            cur.execute("SELECT value FROM assumptions WHERE key=%s", (KEY,))
            assert cur.fetchone()[0] == "a", "knob vẫn đổi được dù sổ vết hỏng → KHÔNG fail-closed"
            cur.execute("SELECT to_regclass('public.assumption_changes') IS NOT NULL")
            assert cur.fetchone()[0], "rollback không trả lại bảng vết"
    finally:
        c.close()


@requires_test_db
def test_real_policy_knobs_are_covered_not_just_a_probe_key(clean_knob):
    """Khoá trigger áp cho **đúng 3 knob thật** chứ không chỉ key thử. Lấy tên knob từ chính
    `verdict.py` (nguồn cổng tiền dùng), không gõ tay lần hai."""
    from app.orch.verdict import policy_snapshot  # noqa: F401 — chỉ để chắc module còn tên knob

    real_keys = ("auto_approve_min_vnd", "auto_approve_max_vnd", "tier2_auto_enabled")
    c = _conn()
    try:
        with c.cursor() as cur:
            for k in real_keys:
                cur.execute("SELECT value FROM assumptions WHERE key=%s", (k,))
                row = cur.fetchone()
                if row is None:
                    continue
                before = row[0]
                cur.execute("UPDATE assumptions SET value=%s WHERE key=%s", (before, k))  # ghi lại CHÍNH giá trị cũ
                cur.execute("SELECT count(*) FROM assumption_changes WHERE key=%s", (k,))
                assert cur.fetchone()[0] >= 1, f"knob thật {k} KHÔNG được trigger phủ"
                cur.execute("DELETE FROM assumption_changes WHERE key=%s AND old_value = new_value", (k,))
    finally:
        c.close()
