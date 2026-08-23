"""s_eval_fix3 wiki_pages cite_as column

Revision ID: 36bcb40843a4
Revises: a3f7e1d92b40
Create Date: 2026-08-23 13:56:37.312832

Eval 23/8 FIX 3 (Q09 — trích dẫn pháp lý ghép sai): agent đọc đúng 2 trang phap-luat liên quan
(bản gốc bị thay + bản sửa đổi) rồi TỰ GHÉP thành 1 số hiệu/điều khoản không tồn tại. Thêm cột
`cite_as` — chuỗi trích dẫn CHUẨN tra-ngược-được, agent CHÉP nguyên văn thay vì tự soạn. Cột
ADDITIVE (nullable, không ảnh hưởng row cũ) — khớp DDL LAB seed_retrieval.py (đã re-sync cùng đợt,
`_ensure_wiki_columns` ALTER TABLE nếu thiếu). Giá trị nạp qua seed_from_lab (KHÔNG phải migration).
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '36bcb40843a4'
down_revision: Union[str, Sequence[str], None] = 'a3f7e1d92b40'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Thêm cột cite_as (nullable) vào wiki_pages — additive, không đụng row cũ."""
    op.add_column("wiki_pages", sa.Column("cite_as", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("wiki_pages", "cite_as")
