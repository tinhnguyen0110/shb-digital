"""[BACKEND] T29-3b — SSE KHÔNG mang chỉ số vận hành tới KHÁCH.

T29-3 cắt `metrics`/`cost` ở **response REST** của conversation-detail, và tao đã tự khai giới hạn:
*"KHÔNG phải bằng chứng khách không bao giờ thấy chỉ số ở bất kỳ đâu — SSE là đường RIÊNG"*.
Task này đi soát chính cái giới hạn đó, và **tìm thấy rò thật**:

`emit_task` bắn NGUYÊN row `task_to_dict(...)` — trong đó có `cost`. Đo trên `shb`: **461/517** task
có `cost` thật (vd `{"cost_usd": 0.0307968}`). Khách xem ca CỦA MÌNH có subscribe SSE được
(`can_access_conv`), nên con số chi phí chảy thẳng tới khách theo thời gian thực — đúng thứ REST đã
cắt. Ẩn một đường mà để hở đường kia thì lời hứa vẫn sai.

⚠️ ĐÍNH CHÍNH (T29-3c — tester bắt): bản đầu của file này khai *"`toolcall` … KHÔNG mang chỉ số"*
— **SAI**. `_emit_toolcall` bắn `cost` **PHẲNG ngay trong `data`** (không bọc trong `task`), nên
bộ cắt bản đầu dò `task`/`message` không thấy → rò nguyên vẹn tới khách. Đo `shb`: 5/2846 tool_call
có `cost`, tool = **`disburse` — đường TIỀN**. Suite cũ không bắt vì fixture `toolcall` trong
`test_non_task_events_pass_through_untouched` **thiếu đúng field nguy hiểm** (`cost`): test
pass-through xanh trên một mẫu không mang thứ đáng lẽ phải bị cắt.

Vì sao lời khai cũ sai: nó dựa trên việc ĐỌC MẮT một đoạn `audit_emit.py` bị cắt ngắn, không phải
quét máy. Lần này danh sách dưới đây lấy từ **quét AST toàn bộ 23 call-site `emit*`**:
· mang chỉ số → `task.created`/`task.status` (`cost` trong row) · `toolcall` (`cost` PHẲNG);
· KHÔNG mang → `card` · `thinking` · `approval.pending` · `approval.decided` ·
  `conversation.status` · `chat.delta` · `ping`;
· `/api/stats/cost` + `/cost-trend` là `require_admin` → không phải đường của khách.
"""

from __future__ import annotations

import json as _json

import psycopg2
import pytest

import app.api.sse as sse_mod
from app.api.metrics_scope import scope_sse_event
from app.db.config import DATABASE_URL
from app.sse import bus, emit

from .conftest import requires_db

TASK_EVENT = {
    "type": "task.status",
    "conversation_id": "c1",
    "seq": None,
    "ts": "2026-08-25T02:00:00+00:00",
    "data": {"task": {"id": "t1", "role": "credit", "title": "Thẩm định",
                      "status": "done", "cost": {"cost_usd": 0.0307968}}},
}


def test_customer_does_not_receive_task_cost_over_sse():
    """**Ca trung tâm** — đúng cái rò task này đi sửa."""
    out = scope_sse_event(TASK_EVENT, "customer")
    assert "cost" not in out["data"]["task"], f"cost vẫn chảy tới khách: {out['data']['task']}"


def test_key_is_deleted_not_nulled():
    """XOÁ KHOÁ chứ không đặt `None` — cùng lý lẽ D-161/T29-3: đặt `None` thì field-set hai vai y
    hệt nhau ("có gửi nhưng rỗng") và lời hứa *không-mang-từ-server* thành thứ KHÔNG ĐO ĐƯỢC."""
    out = scope_sse_event(TASK_EVENT, "customer")
    assert set(out["data"]["task"]) == set(TASK_EVENT["data"]["task"]) - {"cost"}


def test_admin_still_receives_everything_byte_identical():
    """Nửa dễ làm hỏng: Control Tower sống bằng đúng những con số này. Cắt nhầm thì admin mất số
    mà KHÔNG AI BIẾT vì sao — nên khoá bằng so-hệt-nguyên-vẹn, không chỉ 'có cost'."""
    for role in ("admin", "user", None, "vai_la_hoac_token_hong"):
        assert scope_sse_event(TASK_EVENT, role) == TASK_EVENT, f"cắt nhầm của vai {role!r}"


def test_input_event_is_not_mutated():
    """Bus fanout theo CA: MỘT dict event đi tới MỌI subscriber. Nếu hàm này mutate tại chỗ thì
    kết nối KHÁCH sẽ **xoá cost của chính dict mà admin sắp đọc** — rò ngược thành mất dữ liệu, và
    hỏng theo thứ tự tới của subscriber (bug phi-tất-định, gần như không tái hiện được)."""
    import copy

    original = copy.deepcopy(TASK_EVENT)
    scope_sse_event(TASK_EVENT, "customer")
    assert TASK_EVENT == original, "hàm đã mutate event dùng chung trên bus"


def test_non_task_events_pass_through_untouched():
    """⚠️ FIXTURE PHẢI MANG ĐÚNG FIELD NGUY HIỂM (T29-3c, cùng họ D-155 'mẫu lấy từ data thật').
    Bản đầu của test này để fixture `toolcall` KHÔNG có `cost` → nó pass-through, test XANH, và cái
    rò thật lọt qua. Test pass-through chỉ có nghĩa khi mẫu mang đúng thứ đáng lẽ phải bị cắt."""
    for ev in (
        {"type": "chat.delta", "data": {"turn_id": "t", "chunk": "xin chào", "done": False}},
        {"type": "card", "data": {"card": {"id": "c", "kind": "assessment"}}},
        {"type": "thinking", "data": {"task_id": None, "text": "đang đọc hồ sơ"}},
        {"type": "ping", "data": {}},
    ):
        assert scope_sse_event(ev, "customer") == ev, f"đụng nhầm event {ev['type']}"


def test_toolcall_flat_cost_is_stripped_for_customer():
    """**Hồi quy T29-3c — đúng cái tester bắt.** `_emit_toolcall` bắn `cost` PHẲNG ngay trong `data`
    (không bọc trong `task`), nên bản đầu dò `task`/`message` không thấy → rò nguyên vẹn.
    Data thật: 5/2846 tool_call có cost, tool = `disburse` — **đường TIỀN**."""
    ev = {
        "type": "toolcall",
        "conversation_id": "c1",
        "seq": None,
        "ts": "2026-08-25T02:00:00+00:00",
        "data": {"id": 9, "task_id": "t1", "tool": "disburse", "summary": "{...}",
                 "cost": {"cost_usd": 0.0102}},
    }
    out = scope_sse_event(ev, "customer")
    assert "cost" not in out["data"], f"cost phẳng vẫn chảy tới khách: {out['data']}"
    assert out["data"]["tool"] == "disburse", "cắt hụt mất nội dung nghiệp vụ của toolcall"
    assert scope_sse_event(ev, "admin") == ev, "admin phải nhận nguyên vẹn"


def test_flat_metric_keys_beyond_cost_are_also_cut():
    """Chọn RỘNG (`_TASK_METRIC_KEYS`) chứ không chỉ `cost`: quét AST 23 call-site `emit*` cho thấy
    KHÔNG khoá nghiệp vụ nào đụng tập này ngoài chính `cost`, nên lấy rộng đóng luôn cửa cho
    `model`/`duration_ms`/`*_tokens` phẳng mai này mà không cắt nhầm gì hôm nay."""
    ev = {"type": "toolcall", "data": {"tool": "x", "model": "opus", "duration_ms": 12,
                                       "input_tokens": 5, "summary": "giữ"}}
    out = scope_sse_event(ev, "customer")
    assert set(out["data"]) == {"tool", "summary"}, f"còn sót chỉ số phẳng: {out['data']}"


def test_business_content_inside_card_is_never_cut_by_key_name():
    """**Ranh giới cố ý.** `_card_to_dict` spread `**data` do CHÍNH AGENT bơm — một card khoản vay
    có thể mang khoá `cost` nghĩa là **phí khoản vay**, là nội dung nghiệp vụ khách CÓ QUYỀN đọc.
    Cắt theo tên khoá ở đó = cắt nhầm dữ liệu của khách. Chỉ cắt thứ VỎ tự bắn."""
    ev = {"type": "card", "data": {"card": {"id": "c1", "type": "loan_offer",
                                            "cost": {"phi_thu_xep_vnd": 2_000_000}}}}
    assert scope_sse_event(ev, "customer") == ev, "đã cắt nhầm nội dung nghiệp vụ trong card"


def test_malformed_events_do_not_crash_the_stream():
    """SSE là dòng chảy dài; một event dị dạng làm nổ hàm này = đứt stream của khách. Fail về phía
    ĐI TIẾP."""
    for ev in ({"type": "x"}, {"type": "x", "data": None}, {"type": "x", "data": "chuỗi"},
               {"type": "x", "data": {"task": "không-phải-dict"}}, {}):
        assert scope_sse_event(ev, "customer") == ev


def test_future_event_type_carrying_a_task_row_is_covered():
    """Dò theo KHOÁ `task`, không theo tên `type`: loại event mới bắn task row tự động được phủ —
    ngược với whitelist type vốn để lọt cái thứ N."""
    ev = {"type": "task.retried.v2", "data": {"task": {"id": "t9", "cost": {"cost_usd": 1.23}}}}
    assert "cost" not in scope_sse_event(ev, "customer")["data"]["task"]


# ── TÍCH HỢP: endpoint có THẬT SỰ gọi hàm cắt không ────────────────────────────────────────────
# Test đơn vị ở trên chỉ chứng minh HÀM đúng, KHÔNG chứng minh `sse.py` có gọi nó. Đúng cái bẫy đã
# ăn tao sprint này (test route xanh vì soi nhầm chỗ). Ở đây đọc FRAME THẬT chảy ra từ endpoint.


class _FakeReq:
    async def is_disconnected(self):
        return False


def _make_conv(owner: str) -> str:
    cn = psycopg2.connect(DATABASE_URL)
    cn.autocommit = True
    try:
        with cn.cursor() as cur:
            cur.execute(
                "INSERT INTO conversations (user_id, title, status, created_at) VALUES "
                "(%s,'t293b','running',now()) RETURNING id::text",
                (owner,),
            )
            return cur.fetchone()[0]
    finally:
        cn.close()


_ROW = {"id": "t1", "role": "credit", "status": "done", "cost": {"cost_usd": 0.0307968}}


async def _first_data_frame(conv: str, claims: dict) -> dict:
    """Mở stream, bắn 1 task event, trả payload frame `data:` đầu tiên. ĐÓNG iterator ở `finally`
    để `gen()` chạy `bus.unsubscribe` — không đóng thì subscriber rò sang test sau."""
    resp = await sse_mod.sse(conv, _FakeReq(), claims=claims)
    it = resp.body_iterator
    try:
        await it.__anext__()  # ": connected"
        emit.emit_task(conv, "task.status", dict(_ROW))
        frame = await it.__anext__()
        assert frame.startswith("data: "), f"frame lạ: {frame!r}"
        return _json.loads(frame[len("data: ") :].strip())
    finally:
        await it.aclose()


@requires_db
@pytest.mark.asyncio
async def test_endpoint_really_strips_cost_for_customer():
    """Bằng chứng END-TO-END: byte THẬT chảy ra cho KHÁCH không chứa cost."""
    conv = _make_conv("khach_t293b")
    payload = await _first_data_frame(conv, {"role": "customer", "username": "khach_t293b"})
    assert "cost" not in payload["data"]["task"], f"cost chảy tới khách qua SSE: {payload}"
    assert payload["data"]["task"]["id"] == "t1", "cắt hụt mất luôn nội dung task"
    assert bus.conn_count(conv) == 0, "đóng stream mà subscriber chưa được dọn"


@requires_db
@pytest.mark.asyncio
async def test_endpoint_keeps_cost_for_admin():
    """Nửa còn lại: CÙNG một event, admin vẫn nhận đủ. Thiếu test này thì một hàm cắt-sạch-mọi-vai
    cũng xanh — và Control Tower mất số mà không ai biết vì sao."""
    conv = _make_conv("admin")
    payload = await _first_data_frame(conv, {"role": "admin", "username": "admin"})
    assert payload["data"]["task"]["cost"] == _ROW["cost"], f"admin mất số: {payload}"


@requires_db
@pytest.mark.asyncio
async def test_endpoint_really_strips_flat_toolcall_cost_for_customer():
    """END-TO-END cho ĐÚNG ca tester bắt: frame `toolcall` THẬT chảy ra cho khách, không có cost."""
    from app.orch.audit_emit import _emit_toolcall

    conv = _make_conv("khach_t293c")
    row = {"id": 9, "task_id": None, "tool": "disburse", "input": {"amount": 1},
           "cost": {"cost_usd": 0.0102}}
    resp = await sse_mod.sse(conv, _FakeReq(), claims={"role": "customer", "username": "khach_t293c"})
    it = resp.body_iterator
    try:
        await it.__anext__()
        _emit_toolcall(conv, row)
        payload = _json.loads((await it.__anext__())[len("data: ") :].strip())
    finally:
        await it.aclose()
    assert payload["type"] == "toolcall"
    assert "cost" not in payload["data"], f"cost phẳng chảy tới khách qua SSE: {payload['data']}"
    assert payload["data"]["tool"] == "disburse"


@requires_db
@pytest.mark.asyncio
async def test_endpoint_keeps_flat_toolcall_cost_for_admin():
    """Nửa còn lại: admin vẫn thấy đủ cost của toolcall."""
    from app.orch.audit_emit import _emit_toolcall

    conv = _make_conv("admin")
    row = {"id": 9, "task_id": None, "tool": "disburse", "input": {"amount": 1},
           "cost": {"cost_usd": 0.0102}}
    resp = await sse_mod.sse(conv, _FakeReq(), claims={"role": "admin", "username": "admin"})
    it = resp.body_iterator
    try:
        await it.__anext__()
        _emit_toolcall(conv, row)
        payload = _json.loads((await it.__anext__())[len("data: ") :].strip())
    finally:
        await it.aclose()
    assert payload["data"]["cost"] == {"cost_usd": 0.0102}, f"admin mất cost: {payload['data']}"
