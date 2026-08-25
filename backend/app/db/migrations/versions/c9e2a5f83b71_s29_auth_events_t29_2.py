"""S29 T29-2: `auth_events` — vết sự kiện VÀO/RA hệ (login/logout).

Lỗ (quét T28-2 §4): `app/auth/router.py` không ghi vết đăng nhập thành công nào; `otp_challenges`
chỉ giữ challenge (`code_hash`, `attempts`, `used_at`) — biết *mã đã dùng*, không biết *phiên nào
được cấp cho ai lúc nào*. Với ngân hàng thật đây là mục kiểm toán tiêu chuẩn.

── HƯỚNG FAIL: BEST-EFFORT — NGƯỢC HẲN D-159/T29-1, và cố ý ──
Vết knob (D-159) và vết xoá ca (T29-1) đều **fail-closed**: ghi vết hỏng thì việc hỏng theo. Ở đây
**ngược lại**: ghi vết hỏng thì **đăng nhập vẫn phải chạy**. Lý do không phải "cho tiện" mà là
khác biệt về VAI TRÒ của hành động:
· knob = **nút điều khiển tiền tự động chảy** → thà không đổi được còn hơn đổi không vết;
· xoá ca = **hành động huỷ dữ liệu**, vết là một phần của chính nó;
· login = **CỬA VÀO toàn hệ** → chặn nó vì một cuốn sổ PHỤ hỏng là **tự bắn vào chân**: mất luôn
  khả năng vận hành (kể cả khả năng vào sửa chính cái sổ đang hỏng), trong khi thiệt hại của việc
  thiếu một dòng vết đăng nhập nhỏ hơn nhiều so với thiệt hại của việc không ai đăng nhập được.
Cùng khuôn best-effort với sổ bóng (D-135) và chuông cửa (D-152): connection RIÊNG, nuốt lỗi +
log, KHÔNG raise ngược lên đường auth.

── CHỈ GHI SỰ KIỆN, KHÔNG GHI BÍ MẬT ──
Không OTP, không token, không `code_hash`, không mật khẩu, không cookie. Bảng chỉ mang: *ai
(user_id/email đã đăng nhập) · sự kiện gì · lúc nào · qua đường nào*. `source` là tên ĐƯỜNG
(`password` | `otp` | `google` | `logout`), không phải IP/user-agent — chưa có nhu cầu đo, và
thêm dữ liệu cá nhân vào sổ khi chưa cần là đi ngược đúng thứ T26-1 đã cẩn thận tránh.

── LỜI HỨA DỪNG Ở ĐÂU (D-159 — không dùng tính từ tuyệt đối chưa đo được) ──
Bảng ghi **những sự kiện đi qua đường auth của app**. Nó KHÔNG phải bằng chứng "mọi truy cập đều
có vết": phiên đã cấp trước khi bảng này tồn tại vẫn dùng được cookie cũ mà không sinh dòng nào;
và bảng không tự bảo vệ trước `UPDATE/DELETE` bởi user có quyền PG. Muốn mạnh hơn: thu quyền tầng
PG + hạn phiên — việc vận hành, ngoài scope migration này.

Revision ID: c9e2a5f83b71
Revises: b7c3d9e142a8
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "c9e2a5f83b71"
down_revision = "b7c3d9e142a8"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "auth_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Text(), nullable=True),  # NULL ⟺ chưa xác định được (vd logout không phiên)
        sa.Column("event", sa.Text(), nullable=False),  # login | logout
        sa.Column("source", sa.Text(), nullable=False),  # password | otp | google | logout
        sa.Column("at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_auth_events_user_time", "auth_events", ["user_id", "at"])
    op.create_index("ix_auth_events_time", "auth_events", ["at"])
    op.execute(
        "COMMENT ON TABLE auth_events IS "
        "'Sự kiện vào/ra hệ đi qua đường auth của app (login/logout). BEST-EFFORT: ghi vết hỏng "
        "KHÔNG chặn đăng nhập — login là cửa vào toàn hệ, chặn nó vì sổ phụ hỏng là tự bắn chân "
        "(ngược fail-closed của assumption_changes/conversation_deletions, cố ý — xem migration "
        "c9e2a5f83b71). CHỈ ghi sự kiện: không OTP/token/mật khẩu/cookie. KHÔNG phải bằng chứng "
        "mọi-truy-cập-đều-có-vết: phiên cấp trước khi bảng tồn tại vẫn dùng cookie cũ mà không "
        "sinh dòng nào; bảng cũng không tự bảo vệ trước UPDATE/DELETE bởi user có quyền PG.'"
    )


def downgrade() -> None:
    op.drop_index("ix_auth_events_time", table_name="auth_events")
    op.drop_index("ix_auth_events_user_time", table_name="auth_events")
    op.drop_table("auth_events")
