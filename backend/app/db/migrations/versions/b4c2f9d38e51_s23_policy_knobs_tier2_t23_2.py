"""S23 T23-2 — bộ nút chính sách giải ngân vào `assumptions` (sếp chốt 24/8: config, không hardcode)

Thêm 2 row nút chính sách (bảng `assumptions` ĐÃ tồn tại, KHÔNG đổi schema — chỉ seed dữ liệu):
  · `auto_approve_min_vnd` = 500000000  — cận DƯỚI tầng-1, trước đây hardcode
    `verdict.AUTO_APPROVE_THRESHOLD`. Seed ĐÚNG giá trị cũ → hành vi tầng-1 KHÔNG đổi sau migration.
  · `tier2_auto_enabled`   = 'false'    — tầng-2 có được auto không. Seed **false** (mặc định AN
    TOÀN): bật nút này là chấp nhận rủi ro ĐÃ BIẾT — `latest_verdict` khớp assessment theo OWNER,
    không theo hồ sơ, nên MỘT assessment lane=green bất kỳ của owner mở AUTO cho MỌI application
    khác cùng owner (tester repro sạch 24/8: `DSB03/RC-2026-100003` executed, 0 người duyệt).
    Xem khối comment bộ-nút ở `app/orch/verdict.py` trước khi đổi thành 'true'.
  · `auto_approve_max_vnd` — ĐÃ có sẵn (2e9), KHÔNG đụng (D-105/D-115: `legal_classify_profile`
    cũng đọc key này).

Idempotent 2 chiều: upgrade dùng ON CONFLICT DO NOTHING (chạy lại không ghi đè giá trị vận hành
đã chỉnh tay); downgrade CHỈ xoá 2 key này (không đụng key khác).
"""

from collections.abc import Sequence
from typing import Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b4c2f9d38e51"
down_revision: Union[str, Sequence[str], None] = "3a738b718bf9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# (key, value) — giá trị MẶC ĐỊNH an toàn; xem docstring cho lý do từng nút.
_KNOBS = (
    ("auto_approve_min_vnd", "500000000"),
    ("tier2_auto_enabled", "false"),
)


def upgrade() -> None:
    for key, value in _KNOBS:
        op.execute(
            sa.text("INSERT INTO assumptions(key, value) VALUES (:k, :v) ON CONFLICT (key) DO NOTHING").bindparams(
                k=key, v=value
            )
        )


def downgrade() -> None:
    for key, _value in _KNOBS:
        op.execute(sa.text("DELETE FROM assumptions WHERE key = :k").bindparams(k=key))
