"""S29 T29-1: `conversation_deletions` — vết AI XOÁ ca (và xoá mất bao nhiêu).

Lỗ (quét T28-2 §3): `DELETE /api/conversations/{id}` xoá `messages`+`cards`+`tasks`+`conversations`
và **cố ý GIỮ** `tool_calls` + phiếu đã quyết (append-only, D-67 §11 — thiết kế đúng). Nhưng
**không ghi ai bấm xoá, lúc nào**: nội dung hội thoại — thứ khách đọc, thứ agent nói — biến mất mà
sổ không có dòng nào chỉ ra người thực hiện. Vết gián tiếp còn lại chỉ là `tool_calls` mồ côi
(`conv_id` trỏ ca không còn): tra được *"đã từng có ca này"*, không tra được *ai xoá*.

── KHÁC D-159 Ở MỘT ĐIỂM QUAN TRỌNG: ĐÂY ĐƯỢC PHÉP NÓI "AI" ──
`assumption_changes.db_user` là danh tính **PostgreSQL** (cả đội chung user `shb`) nên D-159 phải
tự giới hạn ở *"đổi lúc nào / từ gì sang gì"* và KHÔNG được nói "ai". Bảng này thì khác: xoá ca đi
qua **API có auth**, `deleted_by` lấy từ **claims của phiên đăng nhập** — app biết THẬT ai bấm.
Nên ở đây nói "ai" là nói đúng thứ cơ chế kiểm được. (Giới hạn còn lại, nói cho đủ: nó ghi
*tài khoản nào* thực hiện, không chứng minh được *người ngồi sau tài khoản đó* — chuyện của quản
lý phiên/thiết bị, ngoài scope bảng này.)

── HƯỚNG FAIL: FAIL-CLOSED, cùng lý do D-159 ──
Vết ghi **TRONG CÙNG transaction** với các lệnh DELETE (giao dịch xoá vốn đã là 1-TX, D-67). Ghi
vết hỏng → cú xoá hỏng theo, không có ca "xoá xong mà không ai biết". Ngược với sổ bóng/chuông cửa
(best-effort) vì hai cái kia là QUAN SÁT bên lề, còn đây là **một phần của chính hành động huỷ dữ
liệu**.

`n_messages`/`n_cards`/`n_tasks`: đếm TRƯỚC khi xoá — để sau này đọc sổ biết cú xoá đó cuốn đi bao
nhiêu, chứ không chỉ biết "có xoá".

Revision ID: b7c3d9e142a8
Revises: a2f9e4b81c60
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "b7c3d9e142a8"
down_revision = "a2f9e4b81c60"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "conversation_deletions",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("conv_id", sa.Text(), nullable=False),
        sa.Column("owner_id", sa.Text(), nullable=True),  # user_id của ca bị xoá (ai SỞ HỮU)
        sa.Column("deleted_by", sa.Text(), nullable=False),  # tài khoản BẤM xoá (claims phiên)
        sa.Column("deleted_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("n_messages", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("n_cards", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("n_tasks", sa.Integer(), nullable=False, server_default="0"),
    )
    op.create_index("ix_conversation_deletions_time", "conversation_deletions", ["deleted_at"])
    op.execute(
        "COMMENT ON TABLE conversation_deletions IS "
        "'Vết xoá ca: tài khoản nào xoá ca nào, lúc nào, cuốn đi bao nhiêu message/card/task. Ghi "
        "TRONG CÙNG transaction với lệnh xoá (fail-closed: ghi vết hỏng thì cú xoá hỏng theo). "
        "Bảng KHÔNG tự bảo vệ trước UPDATE/DELETE bởi user có quyền trên DB — muốn bất biến thật "
        "phải thu quyền ở tầng PG (việc vận hành). Nội dung ca đã xoá KHÔNG khôi phục được từ đây; "
        "đây là sổ ghi việc xoá, không phải bản sao lưu.'"
    )
    op.execute(
        "COMMENT ON COLUMN conversation_deletions.deleted_by IS "
        "'TÀI KHOẢN thực hiện (claims phiên đăng nhập tầng app) — khác assumption_changes.db_user "
        "vốn chỉ là user PostgreSQL dùng chung. Ghi được TÀI KHOẢN nào bấm; KHÔNG chứng minh được "
        "người ngồi sau tài khoản đó (chuyện quản lý phiên/thiết bị, ngoài scope bảng này).'"
    )


def downgrade() -> None:
    op.drop_index("ix_conversation_deletions_time", table_name="conversation_deletions")
    op.drop_table("conversation_deletions")
