"""s19 otp challenges table t19_1 — bảng OTP email (S19 T19-1, plan_sprint_19.md)

1 challenge sống/email tại một thời điểm (issue() vô hiệu challenge cũ chưa dùng — set used_at).
code_hash = sha256 hex (KHÔNG plaintext). attempts đếm số lần verify sai (>=5 → khoá, cùng shape
fail như hết hạn/đã dùng — collapse tại app/auth/otp.py, không phân biệt lý do ra ngoài).

Revision ID: 3a738b718bf9
Revises: 36bcb40843a4
Create Date: 2026-08-24 08:37:02.508061

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '3a738b718bf9'
down_revision: Union[str, Sequence[str], None] = '36bcb40843a4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "otp_challenges",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("email", sa.Text(), nullable=False),
        sa.Column("code_hash", sa.Text(), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.PrimaryKeyConstraint("id"),
    )
    # verify() SELECT ... WHERE email=%s ORDER BY created_at DESC LIMIT 1 FOR UPDATE — index email
    # để tránh full-scan khi bảng lớn dần qua nhiều lần issue (rate-limit vẫn giới hạn 5/15').
    op.create_index("ix_otp_challenges_email", "otp_challenges", ["email"])


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index("ix_otp_challenges_email", table_name="otp_challenges")
    op.drop_table("otp_challenges")
