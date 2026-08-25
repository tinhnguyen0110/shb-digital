"""S28 T28-4: `assumption_changes` + trigger — VẾT cho mọi lần đổi knob chính sách.

Lỗ (quét T28-2, `sprints/evidence/t28-2/AUDIT-GAPS.md`): bảng `assumptions` chỉ có `key, value` —
đổi `tier2_auto_enabled` / `auto_approve_min_vnd` / `auto_approve_max_vnd` **không để lại vết nào**.
Câu thanh tra hỏi đầu tiên (*"ngưỡng duyệt bị hạ lúc nào?"*) hệ không trả lời được, trong khi cửa
khách đang trưng *"Hạn mức duyệt do ngân hàng thiết lập"* (D-149).

── VÌ SAO TRIGGER PG, KHÔNG PHẢI ENDPOINT APP ──
Agent ĐÃ bị chặn ghi `assumptions` tại `pg_adapter._ALLOWED_WRITE_RE` (chỉ cho `INSERT INTO
assessments`). Lỗ hở là phía **NGƯỜI**: đường thực tế đổi knob suốt S23→S27 là **`psql` tay**, và
một endpoint app **không bắt được đường đó** — nó chỉ ghi vết cho đường đi qua chính nó. Trigger
nằm ở tầng DB nên bắt **mọi** đường ghi: psql, migration, seed, app. Endpoint (nếu sau này có) là
thứ BỔ SUNG để có thêm `app_source`, không phải thứ thay thế.

── HƯỚNG FAIL: FAIL-CLOSED (cố ý, khác phần lớn chỗ khác trong hệ) ──
Trigger chạy CÙNG transaction với câu ghi và **KHÔNG bắt exception**. Ghi vết hỏng → câu đổi knob
hỏng theo. Ngược hẳn sổ bóng/chuông cửa (best-effort, D-135/D-152) — và ngược có chủ đích: hai cái
kia là QUAN SÁT bên lề, còn đây là **cái nút điều khiển tiền tự động chảy hay không**. Thà không
đổi được ngưỡng còn hơn đổi mà không ai biết. (Muốn đảo lại thì phải bọc `EXCEPTION WHEN OTHERS`
trong hàm trigger — đừng làm nếu chưa hiểu vì sao nó đang không có.)

⚠️ ĐÍNH CHÍNH (T28-4b, migration `a2f9e4b81c60`): comment bảng bản ĐẦU gọi đây là "Sổ APPEND-ONLY"
— SAI, đã sửa. Trigger chỉ INSERT (append theo CƠ CHẾ GHI), nhưng bảng **không tự bảo vệ** trước
`UPDATE/DELETE/TRUNCATE` bởi user có quyền: đo thật, user `shb` xoá được dòng vết và cú xoá đó
không để lại vết nào. Muốn bất biến THẬT phải cấp PG user riêng + thu quyền — việc vận hành.

── LỜI HỨA CỦA VẾT NÀY CHỈ ĐI TỚI ĐÂU (D-129/D-139/D-144) ──
`db_user` là danh tính **PostgreSQL** (`current_user`), KHÔNG phải danh tính nghiệp vụ. Cả đội
dùng chung user `shb` cho `psql`, nên bảng này trả lời được:
    **"knob nào, đổi LÚC NÀO, TỪ giá trị nào SANG giá trị nào, qua ĐƯỜNG nào (app_source)"**
và **KHÔNG** trả lời được *"AI (người nào) đổi"*. Muốn tới mức cá nhân phải cấp PG user riêng cho
từng người/vai — quyết định VẬN HÀNH, không phải việc của migration này. Đừng viết ở đâu rằng
bảng này truy ra được cá nhân.

Revision ID: f4b8c1d72e35
Revises: e1a7f3c95d24
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "f4b8c1d72e35"
down_revision = "e1a7f3c95d24"
branch_labels = None
depends_on = None

# `current_setting('app.change_source', true)` → NULL khi chưa ai SET (tham số `true` = missing_ok).
# Đường app SET LOCAL biến này = tên endpoint; đường `psql` tay để trống → NULL, và **chính cái
# NULL đó là bằng chứng "đổi ngoài luồng ứng dụng"**, không phải dữ liệu thiếu.
_TRIGGER_FN = """
CREATE OR REPLACE FUNCTION log_assumption_change() RETURNS trigger AS $$
BEGIN
    IF (TG_OP = 'INSERT') THEN
        INSERT INTO assumption_changes(key, old_value, new_value, op, app_source)
        VALUES (NEW.key, NULL, NEW.value, TG_OP, current_setting('app.change_source', true));
    ELSIF (TG_OP = 'UPDATE') THEN
        INSERT INTO assumption_changes(key, old_value, new_value, op, app_source)
        VALUES (NEW.key, OLD.value, NEW.value, TG_OP, current_setting('app.change_source', true));
    ELSE
        INSERT INTO assumption_changes(key, old_value, new_value, op, app_source)
        VALUES (OLD.key, OLD.value, NULL, TG_OP, current_setting('app.change_source', true));
    END IF;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;
"""


def upgrade() -> None:
    op.create_table(
        "assumption_changes",
        # BIGSERIAL chứ không UUID: sổ này CHỈ được trigger INSERT thêm, nên thứ tự chèn là thông
        # tin có ích khi 2 thay đổi rơi cùng một mốc `now()` (cùng transaction) — uuid ngẫu nhiên
        # thì mất thứ tự đó.
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("key", sa.Text(), nullable=False),
        sa.Column("old_value", sa.Text(), nullable=True),  # NULL ⟺ INSERT (chưa từng có)
        sa.Column("new_value", sa.Text(), nullable=True),  # NULL ⟺ DELETE (bị xoá)
        sa.Column("op", sa.Text(), nullable=False),  # INSERT | UPDATE | DELETE
        sa.Column("changed_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("db_user", sa.Text(), server_default=sa.text("current_user"), nullable=False),
        sa.Column("app_source", sa.Text(), nullable=True),
    )
    op.create_index("ix_assumption_changes_key_time", "assumption_changes", ["key", "changed_at"])

    op.execute(
        "COMMENT ON TABLE assumption_changes IS "
        "'Sổ APPEND-ONLY mọi thay đổi của assumptions (knob chính sách cổng tiền). Ghi bằng TRIGGER "
        "ở tầng DB nên bắt MỌI đường ghi kể cả psql tay. FAIL-CLOSED: ghi vết hỏng thì cú đổi knob "
        "hỏng theo — xem migration f4b8c1d72e35.'"
    )
    op.execute(
        "COMMENT ON COLUMN assumption_changes.db_user IS "
        "'Danh tính POSTGRES (current_user), KHÔNG phải danh tính nghiệp vụ — cả đội dùng chung "
        "user `shb` cho psql. Bảng này trả lời ĐỔI LÚC NÀO / TỪ GÌ SANG GÌ / QUA ĐƯỜNG NÀO; nó "
        "KHÔNG trả lời AI (người nào) đổi. Muốn tới mức cá nhân phải cấp PG user riêng từng vai.'"
    )
    op.execute(
        "COMMENT ON COLUMN assumption_changes.app_source IS "
        "'Đường ghi tự khai qua SET LOCAL app.change_source (vd tên endpoint). NULL = đổi NGOÀI "
        "luồng ứng dụng (psql tay/migration/seed) — NULL ở đây là BẰNG CHỨNG, không phải thiếu dữ liệu.'"
    )

    op.execute(_TRIGGER_FN)
    op.execute(
        "CREATE TRIGGER trg_assumption_changes "
        "AFTER INSERT OR UPDATE OR DELETE ON assumptions "
        "FOR EACH ROW EXECUTE FUNCTION log_assumption_change();"
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_assumption_changes ON assumptions;")
    op.execute("DROP FUNCTION IF EXISTS log_assumption_change();")
    op.drop_index("ix_assumption_changes_key_time", table_name="assumption_changes")
    op.drop_table("assumption_changes")
