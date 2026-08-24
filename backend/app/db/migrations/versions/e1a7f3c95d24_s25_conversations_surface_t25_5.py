"""S25 T25-5: `conversations.surface` — BỀ MẶT ca được tạo ra ('full' | 'embed').

Vì sao (quan sát S24): trợ lý trong widget nhúng mời khách "xem tờ trình trên canvas" — mà bề mặt
nhúng KHÔNG CÓ canvas. Hứa một thứ không tồn tại, cùng họ D-128, và nguồn là SYSTEM PROMPT chứ
không phải code. Nên ca cần tự biết mình đang được xem ở đâu.

`NOT NULL DEFAULT 'full'` — mọi ca CŨ được backfill bằng đúng `DEFAULT` (Postgres điền ngay lúc
ADD COLUMN), nên **0 đổi hành vi**: ca cũ và client cũ vẫn đi nhánh 'full' y như trước. Chọn
NOT NULL thay vì nullable là có chủ đích (frontend nêu, lead chốt): cột nullable thì MỌI chỗ đọc
phải `?? 'full'`, và chỉ cần một chỗ quên là sinh đúng lớp bug D-128 — "field hợp đồng vắng mặt
biến thành khẳng định mặc định". NOT NULL đẩy việc đó về DB, không ai phải nhớ.

⚠️ `surface` CHỈ điều khiển TRÌNH BÀY. Xem `app/orch/main_prompts.py::surface_prompt_suffix` —
CẤM dùng nó để gate quyền/chọn tool/bỏ check (field do CLIENT khai).

Revision ID: e1a7f3c95d24
Revises: d8e4b17c2f93
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "e1a7f3c95d24"
down_revision = "d8e4b17c2f93"
branch_labels = None
depends_on = None

SURFACE_FULL = "full"


def upgrade() -> None:
    op.add_column(
        "conversations",
        sa.Column("surface", sa.Text(), nullable=False, server_default=SURFACE_FULL),
    )
    op.execute(
        "COMMENT ON COLUMN conversations.surface IS "
        "'Bề mặt ca được TẠO RA: full = app đầy đủ (có canvas/bảng việc) | embed = widget nhúng "
        "trong app ngoài (KHÔNG có canvas). CHỈ điều khiển TRÌNH BÀY (system-prompt variant) — "
        "TUYỆT ĐỐI KHÔNG dùng để gate quyền/chọn tool/bỏ check: field này do CLIENT khai, cái lồng "
        "phải do server suy từ role/token/scope. Không đổi được sau khi tạo (PATCH từ chối).'"
    )


def downgrade() -> None:
    op.drop_column("conversations", "surface")
