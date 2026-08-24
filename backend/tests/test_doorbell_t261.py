"""[BACKEND] T26-1 — CHUÔNG CỬA: reo cho hệ ngoài khi có phiếu chờ duyệt.

3 luật ở docstring `app/orch/doorbell.py` (không lặp). Test bám đúng 3 luật đó:
· LUẬT 1 chuông-không-phải-ống-dẫn → khoá bằng test "không có endpoint nhận quyết định";
· LUẬT 2 payload 5 field vô hại → khoá bằng đếm field CHÍNH XÁC + scanner PII (tái dùng ý T25-8:
  quét theo PATTERN, không quét chuỗi cụ thể);
· LUẬT 3 ngoài-tx-không-chặn-phiếu → khoá bằng "receiver chết mà kết quả gated GIỐNG HỆT".

Không cần mạng: `_post_once` bị monkeypatch. Không cần DB cho nhóm 1-3.
"""

from __future__ import annotations

import json
import re

import pytest

from app.orch import doorbell

APPROVAL_ID = "ap-t261"
ACTION = "disburse"
URL = "http://127.0.0.1:9099/doorbell"


@pytest.fixture
def facts(monkeypatch):
    """Khỏi đụng DB: cố định (status, created_at)."""
    monkeypatch.setattr(doorbell, "_approval_facts", lambda _id: ("pending", "2026-08-25T01:00:00+00:00"))


# ── LUẬT 2 — payload vô hại ────────────────────────────────────────────────────────────────────


def test_payload_has_exactly_five_harmless_fields(facts):
    p = doorbell.build_payload(APPROVAL_ID, ACTION)
    assert set(p) == set(doorbell.PAYLOAD_FIELDS)
    assert len(p) == 5
    assert p["approval_id"] == APPROVAL_ID and p["action"] == ACTION and p["status"] == "pending"
    assert p["tower_url"].endswith(f"/tower/approvals/{APPROVAL_ID}")


def test_payload_carries_no_business_detail(facts):
    """**Chuông báo CÓ VIỆC, không kể VIỆC GÌ.** Đầu bên kia là hệ NGOÀI hạ tầng ngân hàng — thứ
    gửi ra đó là thứ mình không còn kiểm soát được. Quét theo PATTERN (như T25-8) để bắt cả những
    rò chưa từng thấy, không chỉ bắt lại đúng ca đã nghĩ ra."""
    blob = json.dumps(doorbell.build_payload(APPROVAL_ID, ACTION), ensure_ascii=False).lower()
    for pattern, what in [
        (r"amount|so_tien|số tiền|vnd", "số tiền"),
        (r"loan_id|application_id|loan_amount", "khoá hồ sơ/khoản vay"),
        (r"owner|customer|khach|khách|full_name", "danh tính khách"),
        (r"payload|content|message|reason", "nội dung nghiệp vụ"),
        (r"/home/|\.env|[a-z]+_key|secret|token", "nội bộ máy chủ"),
    ]:
        m = re.search(pattern, blob)
        assert not m, f"chuông rò {what}: {m.group(0)!r}"


def test_adding_a_field_requires_touching_the_locked_list():
    """Danh sách 5 field là HỢP ĐỒNG, không phải chi tiết cài đặt: ai thêm field thứ 6 phải sửa
    `PAYLOAD_FIELDS` và do đó chạm hai test trên — không lỡ tay nới payload ra ngoài."""
    assert doorbell.PAYLOAD_FIELDS == ("approval_id", "action", "status", "created_at", "tower_url")


# ── env rỗng = TẮT ─────────────────────────────────────────────────────────────────────────────


def test_empty_env_rings_nothing(monkeypatch):
    """Mặc định phải là KHÔNG bắn đi đâu cả — deploy chưa dùng chuông không đổi hành vi một tí nào,
    và không có gói tin nào rời hệ thống ngoài ý muốn."""
    monkeypatch.delenv("SHB_DOORBELL_URL", raising=False)
    calls = []
    monkeypatch.setattr(doorbell, "_post_once", lambda u, b: calls.append(u) or 200)
    assert doorbell.ring(APPROVAL_ID, ACTION) is False
    assert calls == [], "env rỗng mà vẫn gọi ra ngoài"


def test_whitespace_only_env_is_also_off(monkeypatch):
    monkeypatch.setenv("SHB_DOORBELL_URL", "   ")
    monkeypatch.setattr(doorbell, "_post_once", lambda u, b: 200)
    assert doorbell.ring(APPROVAL_ID, ACTION) is False


# ── LUẬT 3 — hỏng thì thôi, không bao giờ ném ──────────────────────────────────────────────────


def test_rings_once_on_success(monkeypatch, facts):
    monkeypatch.setenv("SHB_DOORBELL_URL", URL)
    calls = []

    def ok(url, body):
        calls.append(json.loads(body))
        return 200

    monkeypatch.setattr(doorbell, "_post_once", ok)
    assert doorbell.ring(APPROVAL_ID, ACTION) is True
    assert len(calls) == 1, "thành công mà vẫn retry — receiver nhận 2 chuông cho 1 phiếu"
    assert set(calls[0]) == set(doorbell.PAYLOAD_FIELDS)


def test_retries_exactly_once_then_gives_up(monkeypatch, facts):
    """Đúng 1 retry rồi THÔI. Không hàng đợi, không outbox (SPEC §14) — một cái chuông cần cơ chế
    giao-hàng-bền thì nó đã thành ống dẫn, và hệ ngoài sẽ bắt đầu TIN rằng luôn nhận được chuông,
    lời hứa ta không giữ nổi. Phiếu vẫn nằm trong Tower; Tower mới là nguồn sự thật."""
    monkeypatch.setenv("SHB_DOORBELL_URL", URL)
    attempts = []

    def boom(url, body):
        attempts.append(1)
        raise TimeoutError("receiver im")

    monkeypatch.setattr(doorbell, "_post_once", boom)
    assert doorbell.ring(APPROVAL_ID, ACTION) is False
    assert len(attempts) == 2, f"phải là 1 lần + 1 retry, thấy {len(attempts)}"


@pytest.mark.parametrize(
    "blow_up",
    [TimeoutError("chậm"), OSError("mạng đứt"), RuntimeError("lỗi lạ chưa ai lường")],
)
def test_never_raises_whatever_happens(monkeypatch, facts, blow_up):
    """Kể cả lỗi KHÔNG thuộc họ mạng: `ring` trả False, không ném. Nó chạy ngay sau khi phiếu đã
    commit — một exception thoát ra từ đây sẽ thành lỗi của lệnh duyệt."""
    monkeypatch.setenv("SHB_DOORBELL_URL", URL)

    def boom(url, body):
        raise blow_up

    monkeypatch.setattr(doorbell, "_post_once", boom)
    assert doorbell.ring(APPROVAL_ID, ACTION) is False


def test_non_2xx_is_failure_not_success(monkeypatch, facts):
    monkeypatch.setenv("SHB_DOORBELL_URL", URL)
    monkeypatch.setattr(doorbell, "_post_once", lambda u, b: 500)
    assert doorbell.ring(APPROVAL_ID, ACTION) is False


def test_broken_payload_build_does_not_escape(monkeypatch):
    monkeypatch.setenv("SHB_DOORBELL_URL", URL)

    def boom(_id, _action):
        raise RuntimeError("dựng payload hỏng")

    monkeypatch.setattr(doorbell, "build_payload", boom)
    assert doorbell.ring(APPROVAL_ID, ACTION) is False


# ── LUẬT 3 (tiếp) — kết quả gated GIỐNG HỆT dù chuông sống hay chết ────────────────────────────


@pytest.mark.asyncio
async def test_pending_result_identical_whether_doorbell_dies(monkeypatch):
    """**Điều kiện nghiệm thu của cả task** — cùng khuôn đã dùng cho sổ bóng: không chỉ "hook nuốt
    lỗi" mà **payload phiếu-chờ-duyệt trả về PHẢI GIỐNG HỆT** dù receiver sống hay chết. Lệch một
    field nghĩa là cái chuông đã can thiệp vào đường duyệt."""
    from app.orch import gated, registry

    payload = {
        "code": "approval_required",
        "message": "'disburse' (loan_id=L1) cần người duyệt",
        "hint": "Đã gửi phiếu chờ duyệt.",
        "retryable": False,
    }
    result = gated._GatedResult(
        payload, emit={"card": {}, "approval_id": APPROVAL_ID, "conv_id": "c1", "action": ACTION}
    )
    monkeypatch.setattr(gated, "_gated_txn", lambda a, c, t, ar: result)
    monkeypatch.setattr(gated, "_emit_approval", lambda emit: None)
    handler = gated.gated("disburse", lambda **kw: None)
    token = registry.CTX_CONV.set("c1")
    try:
        monkeypatch.setattr("app.orch.doorbell.ring", lambda i, a: True)
        alive = await handler({"loan_id": "L1", "amount": 1})

        def boom(i, a):
            raise RuntimeError("receiver chết giữa lúc reo")

        monkeypatch.setattr("app.orch.doorbell.ring", boom)
        dead = await handler({"loan_id": "L1", "amount": 1})
    finally:
        registry.CTX_CONV.reset(token)

    assert alive == dead, "chuông chết làm ĐỔI kết quả phiếu — quan sát đã can thiệp đường duyệt"
    assert json.loads(dead["content"][0]["text"]) == payload


@pytest.mark.asyncio
async def test_auto_branch_does_not_ring(monkeypatch):
    """Chỉ nhánh SINH PHIẾU CHỜ mới reo. Nhánh auto (máy tự quyết, không có phiếu chờ) và replay
    (không sinh phiếu mới) KHÔNG được reo — chuông báo "có việc cho NGƯỜI", mà hai nhánh đó không
    tạo việc cho ai cả."""
    from app.orch import gated, registry

    rings = []
    monkeypatch.setattr("app.orch.doorbell.ring", lambda i, a: rings.append(i) or True)
    monkeypatch.setattr(gated, "_emit_approval", lambda emit: None)
    monkeypatch.setattr(gated, "_notify_disbursed", lambda c, p: None)
    monkeypatch.setattr("app.orch.shadow_reviews.record_auto_decision", lambda *a, **k: None)

    auto = gated._GatedResult({"ok": True}, emit={"card": {}, "conv_id": "c1", "auto": True}, fresh_disburse=True)
    monkeypatch.setattr(gated, "_gated_txn", lambda a, c, t, ar: auto)
    token = registry.CTX_CONV.set("c1")
    try:
        await gated.gated("disburse", lambda **kw: None)({"loan_id": "L1"})
    finally:
        registry.CTX_CONV.reset(token)
    assert rings == [], "nhánh auto reo chuông — không có phiếu nào chờ người duyệt"


# ── LUẬT 1 — chuông KHÔNG phải ống dẫn ────────────────────────────────────────────────────────


def test_no_inbound_decision_endpoint_exists():
    """**Khoá LUẬT 1 bằng máy.** Chuông là thông báo MỘT CHIỀU: không có route nào cho phép hệ
    ngoài GỬI QUYẾT ĐỊNH vào. Người bấm link → đăng nhập Tower → duyệt qua đúng
    `POST /api/approvals/{id}/decide` (authz + phanh + vết kiểm toán nguyên vẹn).

    Test này tồn tại để chặn một cú "cho duyệt luôn từ Slack cho tiện" trong tương lai — nó sẽ
    phải xoá test này một cách CÓ Ý THỨC, không lỡ tay thêm được."""
    from app.main import app

    # Dùng `openapi()["paths"]` chứ KHÔNG duyệt `app.routes`: bản FastAPI này giữ router con trong
    # wrapper `_IncludedRouter` (không có `.path`), nên duyệt routes thô chỉ thấy 5 route gốc và
    # test sẽ "xanh" vì KHÔNG THẤY GÌ CẢ — một phép đo rỗng nghĩa đội lốt phép đo sạch. (Bản đầu
    # của test này fail đúng vì vậy: nó không tìm thấy cả đường `decide` hợp lệ.)
    paths = set(app.openapi()["paths"])
    for p in paths:
        low = p.lower()
        assert "doorbell" not in low, f"có route doorbell inbound: {p}"
        assert not ("webhook" in low and "approv" in low), f"có webhook nhận quyết định: {p}"
    # đường quyết định DUY NHẤT vẫn phải còn đó
    assert any("/api/approvals/" in p and "decide" in p for p in paths), "mất đường decide hợp lệ"
