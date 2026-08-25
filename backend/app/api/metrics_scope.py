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


def scope_sse_event(event: dict[str, Any], role: str | None) -> dict[str, Any]:
    """Bản SAO của 1 event SSE đã cắt chỉ số nếu `role == 'customer'` (T29-3b).

    ── VÌ SAO CẮT Ở ĐÂY, KHÔNG CẮT LÚC `emit()` ──
    Bus SSE fanout **theo ca**: MỘT event publish ra tới MỌI subscriber của ca đó — admin đang xem
    Control Tower và khách đang xem ca của mình có thể nghe CÙNG một event. Cắt lúc `emit()` thì
    admin mất số (đúng cái hỏng mà `scope_conversation_detail` cố ý tránh). Chỉ ở **từng kết nối**
    mới biết vai người nghe, nên đó là chỗ duy nhất cắt được đúng.

    ── CẮT GÌ ──
    `data.task.cost` (event `task.created`/`task.status` bắn NGUYÊN row `task_to_dict`, gồm `cost`).
    Đo trên `shb`: 461/517 task có `cost` thật (vd `{"cost_usd": 0.0307968}`) — rò THẬT, không phải
    lo xa. Các event khác (`card`/`toolcall`/`thinking`/`approval.*`/`chat.delta`/`ping`) đã soát:
    KHÔNG mang chỉ số, nên không đụng tới.

    Dò theo **KHOÁ `task` trong `data`**, không theo tên `type`: event kiểu mới bắn task row sẽ tự
    động được phủ, không cần ai nhớ cập nhật danh sách type — cùng lý lẽ "cắt cả cụm" ở trên.
    Dùng LẠI `_strip_task`/`_strip_message` (1 định nghĩa "chỉ số là gì", không chép logic lần 2).

    ── T29-3c: CẮT THÊM CHỈ SỐ PHẲNG Ở TOP-LEVEL `data` ──
    Bản đầu chỉ dò `task`/`message` nên **lọt `toolcall`**: `_emit_toolcall` (`audit_emit.py`) bắn
    `cost` **phẳng ngay trong `data`**, không bọc trong row nào. Đo trên `shb`: 5/2846 tool_call có
    `cost`, và tool đó là **`disburse` — đường TIỀN**. Ít không có nghĩa là nhẹ.

    **Chọn RỘNG (cả `_TASK_METRIC_KEYS`) chứ không chỉ `cost`** — lý do đo được, không phải cho
    chắc: quét AST toàn bộ 23 call-site `emit*`, tập khoá top-level thật là {`phieu`, `card`, `id`,
    `task_id`, `tool`, `summary`, `cost`, `text`, `task`, `status`, `turn_id`, `chunk`, `done`,
    `full_text`} — KHÔNG khoá nghiệp vụ nào đụng `_TASK_METRIC_KEYS` ngoài chính `cost`. Nên lấy
    rộng thì đóng luôn cửa cho `model`/`duration_ms`/`*_tokens` phẳng mai này, mà không cắt nhầm gì
    hôm nay.

    **KHÔNG đệ quy vào `card`/`phieu`** — ranh giới cố ý: `_card_to_dict` spread `**data` do CHÍNH
    AGENT bơm, nên một card khoản vay hoàn toàn có thể mang khoá `cost` với nghĩa **phí/chi phí của
    khoản vay** — nội dung nghiệp vụ khách CÓ QUYỀN đọc. Cắt theo tên khoá ở đó là cắt nhầm dữ liệu
    của khách. Ở đây chỉ cắt thứ **VỎ tự bắn**: top-level `data`, `task`, `message`."""
    if role != CUSTOMER_ROLE:
        return event
    data = event.get("data")
    if not isinstance(data, dict):
        return event
    new_data = {k: v for k, v in data.items() if k not in _TASK_METRIC_KEYS}
    changed = len(new_data) != len(data)
    if isinstance(data.get("task"), dict):
        new_data["task"] = _strip_task(data["task"])
        changed = True
    if isinstance(data.get("message"), dict):
        new_data["message"] = _strip_message(data["message"])
        changed = True
    return {**event, "data": new_data} if changed else event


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
