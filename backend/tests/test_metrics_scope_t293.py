"""[BACKEND] T29-3 — chỉ số vận hành bị CẮT TẠI NGUỒN cho role `customer`.

D-161 trước đây chỉ **ẩn khi trình bày**: FE giấu cost/token/model cho khách nhưng server VẪN gửi
→ **mở DevTools là thấy**. Ẩn ở tầng trình bày không phải là không tiết lộ. T29-3 nâng thành
**không gửi đi**.

Trọng tâm test: **so FIELD-SET giữa 2 role trên CÙNG một ca** — đó là phép đo duy nhất phân biệt
được "không gửi" với "gửi nhưng rỗng".
"""

from __future__ import annotations

from app.api.metrics_scope import scope_conversation_detail

ADMIN_DETAIL = {
    "conversation": {"id": "c1", "surface": "full"},
    "messages": [
        {
            "id": "m1",
            "content": "Hạn mức của anh/chị là 500 triệu.",
            "meta": {"metrics": {"model": "claude-sonnet-5", "cost_usd": 0.0371133, "output_tokens": 1139}},
        },
        {"id": "m2", "content": "xin chào", "meta": None},
    ],
    "tasks": [{"id": "t1", "role": "credit", "status": "done", "cost": 0.0123, "title": "Thẩm định"}],
    "cards": [{"id": "k1"}],
}


def test_customer_response_carries_no_metrics_at_all():
    out = scope_conversation_detail(ADMIN_DETAIL, "customer")
    assert "metrics" not in (out["messages"][0]["meta"] or {}), "khách vẫn nhận metrics của message"
    assert "cost" not in out["tasks"][0], "khách vẫn nhận cost của task"
    import json

    blob = json.dumps(out, ensure_ascii=False)
    for leak in ("cost_usd", "output_tokens", "claude-sonnet", "0.0371133", "0.0123"):
        assert leak not in blob, f"chỉ số {leak!r} vẫn lọt tới khách"


def test_admin_shape_is_byte_identical():
    """**D-149 shape-lock**: bản admin KHÔNG được đổi một field nào — Control Tower sống bằng đúng
    những con số này. Cắt nhầm phía admin thì Tower mất số mà không ai biết vì sao."""
    assert scope_conversation_detail(ADMIN_DETAIL, "admin") == ADMIN_DETAIL


def test_business_content_survives_for_customer():
    """Chiều ngược: cắt CHỈ SỐ, không cắt NỘI DUNG. Khách vẫn phải đọc được câu trả lời, tiêu đề
    task, trạng thái — cắt nhầm chúng thì đây thành cú vá nuốt nội dung."""
    out = scope_conversation_detail(ADMIN_DETAIL, "customer")
    assert out["messages"][0]["content"] == "Hạn mức của anh/chị là 500 triệu."
    t = out["tasks"][0]
    assert t["title"] == "Thẩm định" and t["status"] == "done" and t["role"] == "credit"
    assert out["conversation"] == ADMIN_DETAIL["conversation"] and out["cards"] == ADMIN_DETAIL["cards"]


def test_field_set_differs_between_roles_on_the_same_case():
    """Phép đo dispatch yêu cầu: CÙNG ca, 2 role, so FIELD-SET. Đây là thứ duy nhất phân biệt
    "không gửi" với "gửi nhưng đặt None" — nếu chỉ set None thì 2 field-set y hệt nhau và lời hứa
    'không mang từ server' không đo được."""
    cus = scope_conversation_detail(ADMIN_DETAIL, "customer")
    adm = scope_conversation_detail(ADMIN_DETAIL, "admin")
    assert set(adm["tasks"][0]) - set(cus["tasks"][0]) == {"cost"}
    assert set(adm["messages"][0]["meta"]) - set(cus["messages"][0]["meta"] or {}) == {"metrics"}


def test_unknown_or_missing_role_keeps_everything():
    """Mặc định GIỮ, chỉ cắt khi biết CHẮC người đọc là khách — fail về phía "admin thấy đủ số"
    chứ không về phía "cắt nhầm của người cần nó"."""
    for role in (None, "", "user", "admin", "rm", "CUSTOMER"):
        assert scope_conversation_detail(ADMIN_DETAIL, role) == ADMIN_DETAIL, f"role={role!r} bị cắt nhầm"


def test_does_not_mutate_input():
    """Phép biến đổi ở tầng TRẢ RA, không được làm bẩn dict gốc mà chỗ khác có thể đang dùng."""
    import copy

    before = copy.deepcopy(ADMIN_DETAIL)
    scope_conversation_detail(ADMIN_DETAIL, "customer")
    assert ADMIN_DETAIL == before, "đã mutate input"


def test_message_without_meta_or_odd_shape_survives():
    """Shape lạ/đời cũ (meta None, meta không phải dict, phần tử không phải dict) → không nổ."""
    odd = {
        "messages": [{"id": "m", "meta": None}, {"id": "m2", "meta": "chuỗi lạ"}, "không-phải-dict"],
        "tasks": ["không-phải-dict"],
        "conversation": {},
        "cards": [],
    }
    out = scope_conversation_detail(odd, "customer")
    assert out["messages"][0]["meta"] is None and out["messages"][2] == "không-phải-dict"
    assert out["tasks"] == ["không-phải-dict"]
