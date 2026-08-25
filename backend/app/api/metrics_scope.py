"""metrics_scope.py (T29-3) — CẮT chỉ số vận hành TẠI NGUỒN theo role.

Nâng D-161 từ *ẩn-khi-trình-bày* lên *không-gửi-đi*: trước đây FE ẩn cost/token/model cho khách,
nhưng server VẪN gửi → **mở DevTools là thấy**. Ẩn ở tầng trình bày không phải là không tiết lộ.

── CẮT GÌ ──
· `messages[].meta.metrics` — `model`, `cost_usd`, `duration_ms`, `input_tokens`,
  `output_tokens`, `cache_*` (đo trên `shb`: đây đúng là hình dạng thật đang lưu);
· `tasks[].cost`.
Đó là **chi phí vận hành nội bộ của ngân hàng**, không phải dữ liệu của khách; khách không có lý
do nghiệp vụ nào để đọc "câu trả lời này tốn 0.037 USD" hay "chạy bằng model nào".

── CẮT CHO AI ──
CHỈ role `customer`. **`admin`/`user` giữ NGUYÊN shape** — D-149 shape-lock của bản admin không
được đổi, và Control Tower sống bằng đúng những con số này.

── VÌ SAO XOÁ KHOÁ, KHÔNG PHẢI ĐẶT `None` ──
Đặt `None` thì field-set hai role vẫn giống nhau — tức "có gửi, nhưng rỗng", và người đọc response
không phân biệt được "hệ không gửi" với "hệ gửi nhưng chưa tính được". Xoá khoá làm lời hứa
*"không mang từ server"* trở thành thứ **đo được bằng cách so field-set** (đúng phép đo dispatch
yêu cầu).

⚠️ Giới hạn — khai để không ai đọc quá (D-159): hàm này cắt ở **response REST của conversation
detail**. Nó KHÔNG phải bằng chứng "khách không bao giờ thấy chỉ số ở bất kỳ đâu": SSE và các
endpoint khác là đường RIÊNG, phải soát riêng nếu muốn nói câu đó.
"""

from __future__ import annotations

from typing import Any

CUSTOMER_ROLE = "customer"

# Khoá chỉ-số trong `messages[].meta`. Cắt CẢ CỤM `metrics` thay vì liệt từng field con: thêm
# field mới vào metrics (đời sau) sẽ tự động bị cắt, không cần ai nhớ cập nhật danh sách này.
_MESSAGE_METRIC_KEY = "metrics"
# Khoá chỉ-số trên `tasks[]` (shape hiện tại chỉ có `cost`; liệt thêm vài tên hay gặp để nếu
# `task_to_dict` mở rộng thì không lọt im lặng).
_TASK_METRIC_KEYS = (
    "cost",
    "input_tokens",
    "output_tokens",
    "cache_read_tokens",
    "cache_create_tokens",
    "duration_ms",
    "model",
)


def _strip_message(msg: dict[str, Any]) -> dict[str, Any]:
    meta = msg.get("meta")
    if not isinstance(meta, dict) or _MESSAGE_METRIC_KEY not in meta:
        return msg
    return {**msg, "meta": {k: v for k, v in meta.items() if k != _MESSAGE_METRIC_KEY}}


def _strip_task(task: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in task.items() if k not in _TASK_METRIC_KEYS}


def scope_conversation_detail(detail: dict[str, Any], role: str | None) -> dict[str, Any]:
    """Bản SAO của conversation-detail đã cắt chỉ số nếu `role == 'customer'`.

    KHÔNG mutate input (cùng lý do `redact_messages`: đây là phép biến đổi ở tầng TRẢ RA, không
    phải sửa dữ liệu). Role khác → trả nguyên vẹn, kể cả `None`/role lạ: **mặc định là GIỮ**, chỉ
    cắt khi biết CHẮC người đọc là khách. Fail về phía "admin thấy đủ số" chứ không về phía "cắt
    nhầm của người cần nó" — cắt nhầm thì Control Tower mất số mà không ai biết vì sao."""
    if role != CUSTOMER_ROLE:
        return detail
    out = dict(detail)
    if isinstance(detail.get("messages"), list):
        out["messages"] = [_strip_message(m) if isinstance(m, dict) else m for m in detail["messages"]]
    if isinstance(detail.get("tasks"), list):
        out["tasks"] = [_strip_task(t) if isinstance(t, dict) else t for t in detail["tasks"]]
    return out
