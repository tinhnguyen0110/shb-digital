"""S25 T25-6b: `shadow_reviews.type_check` — điều kiện LOẠI VAY có được áp hay không.

Phương án D của `sprints/proposal_loan_type_t25_6.md` (lead duyệt): KHÔNG thêm
`loans.loan_type` (backfill chỉ phủ 7/26 = 27%, và LAB seed không có nguồn loại vay cho khoản
vay — mọi giá trị điền vào sẽ do VỎ bịa, rồi hệ dùng nó quyết định TIỀN). Thay vào đó làm việc
BỎ QUA trở nên hiện hình và ĐẾM ĐƯỢC — có con số rồi mới phán được cột kia có đáng không.

`enforced` ⟺ cả hai phía xác định loại vay nên `_verdict_covers_amount` thật sự so;
`skipped_no_source` ⟺ đường giải ngân không có nguồn loại vay (đường `loan_id`, 84% phiếu thật).
NULL ⟺ dòng cũ trước T25-6b, hoặc ca không tra được verdict.

Revision ID: d8e4b17c2f93
Revises: c7d1e93a54f2
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "d8e4b17c2f93"
down_revision = "c7d1e93a54f2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("shadow_reviews", sa.Column("type_check", sa.Text(), nullable=True))
    op.execute(
        "COMMENT ON COLUMN shadow_reviews.type_check IS "
        "'enforced = điều kiện loại vay ĐƯỢC áp (cả hai phía xác định); skipped_no_source = đường "
        "giải ngân không có nguồn loại vay (loans thiếu cột, LAB seed không có dữ liệu) nên điều "
        "kiện bị BỎ QUA — KHÔNG phải lỗi, là sự thật về dữ liệu, nhưng phải đếm được. NULL = dòng "
        "trước T25-6b hoặc không tra được verdict. Xem sprints/proposal_loan_type_t25_6.md.'"
    )
    op.create_index("ix_shadow_reviews_type_check", "shadow_reviews", ["type_check"])


def downgrade() -> None:
    op.drop_index("ix_shadow_reviews_type_check", table_name="shadow_reviews")
    op.drop_column("shadow_reviews", "type_check")
