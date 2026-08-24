"""S24 T24-3: bảng shadow_reviews — sổ đối chiếu bóng (máy đề xuất vs người quyết).

Thiết kế + 3 luật: docstring `app/orch/shadow_reviews.py` (không lặp ở đây).

HAI cột khoá nullable (`application_id` + `loan_id`) + `subject_kind`, KHÔNG một cột
`application_id` như plan phác — đo thật trên `approvals` (24/8): 73 phiếu, **61 chỉ có
`loan_id`** (`disburse`), 12 có `application_id` (`ops_disburse`), và KHÔNG có đường join giữa
hai không gian id (`loans` không có cột application; `applications` không có cột loan). Khoá theo
mỗi `application_id` thì 84% dòng sổ NULL và không tra lại được với gì.

Bảng THUẦN QUAN SÁT: không FK cứng sang `approvals`/`applications`/`loans` — sổ bóng ghi ngoài
transaction duyệt (best-effort), một FK vi phạm sẽ biến lỗi-ghi-sổ thành lỗi-chặn-duyệt, đúng
thứ D-117 cấm.

Revision ID: c7d1e93a54f2
Revises: b4c2f9d38e51
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "c7d1e93a54f2"
down_revision = "b4c2f9d38e51"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "shadow_reviews",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=False),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        # quan sát, KHÔNG ràng buộc FK (xem docstring)
        sa.Column("approval_id", sa.Text(), nullable=True),
        sa.Column("conv_id", sa.Text(), nullable=True),
        sa.Column("action", sa.Text(), nullable=True),
        # hai không gian khoá tách rời — xem docstring
        sa.Column("application_id", sa.Text(), nullable=True),
        sa.Column("loan_id", sa.Text(), nullable=True),
        sa.Column("subject_kind", sa.Text(), nullable=True),
        # ý kiến của MÁY tại thời điểm quan sát
        sa.Column("machine_lane", sa.Text(), nullable=True),
        sa.Column("machine_verdict_id", sa.Text(), nullable=True),
        sa.Column("machine_amount_vnd", sa.Numeric(), nullable=True),
        sa.Column("machine_reason", sa.Text(), nullable=True),
        # LUẬT 3: phạm vi khớp verdict ghi thẳng vào dữ liệu (owner-scoped — D-120)
        sa.Column("verdict_scope", sa.Text(), nullable=True),
        # quyết định của NGƯỜI — NULL ⟺ dòng máy tự quyết, chưa ai lật
        sa.Column("human_decision", sa.Text(), nullable=True),
        sa.Column("decided_by", sa.Text(), nullable=True),
        sa.Column("source", sa.Text(), nullable=False),
        sa.Column("ts", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    # truy vấn chính của `agreement_stats`: lọc theo (human_decision IS NULL?) × machine_lane
    op.create_index("ix_shadow_reviews_lane_human", "shadow_reviews", ["machine_lane", "human_decision"])
    op.create_index("ix_shadow_reviews_ts", "shadow_reviews", ["ts"])

    # Chú thích NGAY TRONG SCHEMA — ai mở bảng bằng psql/DBeaver 3 sprint sau sẽ đọc được giới hạn
    # mà không cần tìm tới docstring Python. Hai chú thích này chống đúng hai cách đọc sai đắt nhất:
    op.execute(
        "COMMENT ON COLUMN shadow_reviews.human_decision IS "
        "'NULL = CHƯA TỪNG CÓ CƠ CHẾ NGƯỜI LẬT phiếu máy tự quyết (store_approvals.decide chỉ nhận "
        "status=pending) — TUYỆT ĐỐI KHÔNG đọc thành người-đồng-ý/đồng-thuận-im-lặng. Dòng NULL "
        "được đếm riêng ở excluded.auto_no_human, không vào mẫu số tỉ lệ trùng.'"
    )
    op.execute(
        "COMMENT ON COLUMN shadow_reviews.machine_lane IS "
        "'Verdict khớp theo OWNER (khách), KHÔNG theo hồ sơ — latest_verdict là owner-scoped, và "
        "đường disburse type-skip (D-120). Xem cột verdict_scope. KHÔNG suy ra máy-đã-thẩm-định-"
        "đúng-hồ-sơ-này.'"
    )


def downgrade() -> None:
    op.drop_index("ix_shadow_reviews_ts", table_name="shadow_reviews")
    op.drop_index("ix_shadow_reviews_lane_human", table_name="shadow_reviews")
    op.drop_table("shadow_reviews")
