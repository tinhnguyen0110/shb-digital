"""S28 T28-4b: sửa WORDING `COMMENT ON TABLE assumption_changes` — bỏ "APPEND-ONLY".

[FAIL wording, tester T28-5 bắt]: comment cũ gọi bảng là *"Sổ APPEND-ONLY"*, trong khi tester
chứng minh SỐNG rằng user `shb` **UPDATE/DELETE/TRUNCATE được** trên chính sổ vết đó. Bằng chứng
đắt nhất đến từ chính tác giả: lúc nghiệm thu T28-4, backend **tự tay `DELETE` 2 dòng vết** khỏi
`shb` để dọn DB demo — và thao tác đó **không để lại dấu vết nào**. Tức cụm "APPEND-ONLY" mô tả
sai đúng thứ nó đang mô tả.

Trong ngữ cảnh **sổ cho thanh tra**, "append-only" bị đọc thành *"không sửa/xoá được"* — một lời
hứa MẠNH HƠN cơ chế thật. Đây là cùng họ lỗi H1 đã sửa ở cửa khách (D-129), tờ khai admin (D-139)
và vết kiểm toán phiếu (D-146); lần này nó nằm ngay trên **nhãn của chính cuốn sổ**, chỗ người
kiểm toán đọc đầu tiên.

Sửa bằng migration MỚI (không sửa file `f4b8c1d72e35` đã áp — tránh drift giữa file và DB thật).
Chỉ chạy lại `COMMENT ON TABLE`; không đụng bảng, cột, trigger, dữ liệu.

Revision ID: a2f9e4b81c60
Revises: f4b8c1d72e35
"""

from __future__ import annotations

from alembic import op

revision = "a2f9e4b81c60"
down_revision = "f4b8c1d72e35"
branch_labels = None
depends_on = None

_HONEST = (
    "COMMENT ON TABLE assumption_changes IS "
    "'Sổ vết đổi knob chính sách (cổng tiền). Trigger CHỈ INSERT — append theo CƠ CHẾ GHI. "
    "⚠️ Bảng KHÔNG tự bảo vệ trước UPDATE/DELETE/TRUNCATE bởi user có quyền trên DB (đo thật: "
    "user `shb` xoá được dòng vết, và thao tác xoá đó không để lại vết nào). Muốn bất biến THẬT "
    "phải cấp PG user riêng + thu quyền trên bảng này — việc VẬN HÀNH, ngoài scope code. "
    "Sổ trả lời: knob nào · đổi LÚC NÀO · TỪ gì SANG gì · qua ĐƯỜNG nào (app_source). "
    "Sổ KHÔNG trả lời: AI (người nào) đổi — xem COMMENT của cột db_user.'"
)

_OLD = (
    "COMMENT ON TABLE assumption_changes IS "
    "'Sổ APPEND-ONLY mọi thay đổi của assumptions (knob chính sách cổng tiền). Ghi bằng TRIGGER "
    "ở tầng DB nên bắt MỌI đường ghi kể cả psql tay. FAIL-CLOSED: ghi vết hỏng thì cú đổi knob "
    "hỏng theo — xem migration f4b8c1d72e35.'"
)


def upgrade() -> None:
    op.execute(_HONEST)


def downgrade() -> None:
    op.execute(_OLD)
