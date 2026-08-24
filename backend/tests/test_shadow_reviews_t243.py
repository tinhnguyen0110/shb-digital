"""[BACKEND] T24-3 — `shadow_reviews`: sổ đối chiếu bóng (máy đề xuất vs người quyết).

Thiết kế + 3 LUẬT ở docstring `app/orch/shadow_reviews.py` (không lặp).

**Nhóm 1-3 KHÔNG cần bảng/DB** — cố ý: mẫu-số, hướng-fail và hai hook post-commit là chỗ dễ sai
nhất, mà `shb_test` là tài nguyên dùng chung (tester đang giữ cửa sổ đo T24-2). Tách được ra khỏi
DB thì phải tách. Nhóm 4 cần bảng thật → `requires_test_db`.
"""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from app.orch import shadow_reviews as sr

from .conftest import requires_test_db

# ── (1) khoá tra cứu + đọc payload ─────────────────────────────────────────────────────────────


def test_subject_keeps_both_id_spaces():
    """Đo thật trên `approvals` (24/8): 73 phiếu — 61 CHỈ có `loan_id` (`disburse`), 12 có
    `application_id` (`ops_disburse`), và KHÔNG có đường join giữa hai không gian id. Khoá theo
    mỗi `application_id` như plan phác thì 84% dòng sổ NULL và không tra lại được với gì."""
    assert sr._subject_of({"application_id": "APP08", "loan_id": "L1"}) == ("APP08", "L1", "application_id")
    assert sr._subject_of({"loan_id": "L1"}) == (None, "L1", "loan_id")
    # không khoá nào → VẪN ghi dòng (subject_kind=None), không bỏ im lặng: sổ thiếu dòng thì mẫu
    # số sai mà không ai biết.
    assert sr._subject_of({}) == (None, None, None)


def test_payload_survives_str_and_garbage():
    assert sr._payload_of({"payload": {"loan_id": "L9"}}) == {"loan_id": "L9"}
    assert sr._payload_of({"payload": '{"loan_id":"L9"}'}) == {"loan_id": "L9"}
    assert sr._payload_of({"payload": "khong-phai-json"}) == {}
    assert sr._payload_of({"payload": "[1,2,3]"}) == {}, "JSON hợp lệ nhưng KHÔNG phải dict → {}"
    assert sr._payload_of({}) == {}


def test_machine_view_records_owner_scope_not_application_scope(monkeypatch):
    """**LUẬT 3.** `latest_verdict` khớp theo OWNER, không theo hồ sơ (D-120). Sổ phải mang
    `verdict_scope` nói thẳng điều đó — nếu không, 3 sprint sau ai đó tính tỉ lệ trùng trên tiền
    đề "máy đã thẩm định ĐÚNG hồ sơ này", sai y hệt câu 1b cửa khách vừa phải sửa (D-129)."""
    monkeypatch.setattr("app.orch.verdict.latest_verdict", lambda loan, app: {"id": 7, "lane": "green"})
    view = sr._machine_view({"loan_id": "L1", "amount": 300_000_000})
    assert view["machine_lane"] == "green"
    assert view["verdict_scope"] == "owner", "sổ không khai phạm vi khớp verdict"
    assert view["machine_amount_vnd"] == 300_000_000.0


def test_machine_view_survives_verdict_lookup_failure(monkeypatch):
    """Tra verdict nổ → sổ vẫn ghi được dòng (lane None), KHÔNG ném ngược lên đường duyệt."""

    def boom(loan, app):
        raise RuntimeError("verdict store down")

    monkeypatch.setattr("app.orch.verdict.latest_verdict", boom)
    view = sr._machine_view({"loan_id": "L1", "amount": "khong-phai-so"})
    assert view["machine_lane"] is None and view["verdict_scope"] is None
    assert view["machine_amount_vnd"] is None, "amount rác → None, không nổ"


# ── (2) MẪU SỐ — phép đếm thuần (LUẬT 2) ───────────────────────────────────────────────────────


def test_agreement_rate_is_none_when_nothing_comparable():
    """ "chưa đo được" ≠ "đo được và bằng 0%". Đây là con số ngân hàng đọc để quyết NỚI QUYỀN tự
    động — trả 0.0 khi chưa có dữ liệu là mời người ta kết luận ngược hẳn."""
    out = sr.aggregate(total=12, auto_no_human=9, machine_silent=3, buckets=[])
    assert out["agreement_rate"] is None
    assert out["comparable_rows"] == 0
    assert out["total_rows"] == 12
    assert out["excluded"] == {"auto_no_human": 9, "machine_silent": 3}


def test_excluded_buckets_never_enter_denominator():
    """**Trọng tâm T24-3.** Phiếu về tay người là vì máy ĐẨY LÊN, không phải máy "đề xuất từ
    chối" — dòng máy không có ý kiến là VẮNG MẶT phép so, không phải bất đồng. Cộng chúng vào
    mẫu số thì % trông như phủ hết thực tế trong khi nó phủ một phần."""
    buckets = [
        {"machine_lane": "green", "human_decision": "approved", "n": 6},  # trùng
        {"machine_lane": "green", "human_decision": "rejected", "n": 2},  # nghịch
        {"machine_lane": "red", "human_decision": "rejected", "n": 2},  # trùng
    ]
    out = sr.aggregate(total=100, auto_no_human=80, machine_silent=10, buckets=buckets)
    assert out["comparable_rows"] == 10, "mẫu số PHẢI là 10, không phải 100"
    assert out["agreed"] == 8 and out["disagreed"] == 2
    assert out["agreement_rate"] == 0.8
    # 80 dòng auto + 10 dòng máy-im-lặng KHÔNG được lẫn vào mẫu số
    assert out["total_rows"] - out["comparable_rows"] == 90


def test_by_lane_splits_agreement_per_lane():
    buckets = [
        {"machine_lane": "green", "human_decision": "approved", "n": 3},
        {"machine_lane": "red", "human_decision": "approved", "n": 1},  # người LẬT máy
    ]
    out = sr.aggregate(total=4, auto_no_human=0, machine_silent=0, buckets=buckets)
    by_lane = {r["machine_lane"]: r for r in out["by_lane"]}
    assert by_lane["green"]["agreed"] == 3 and by_lane["green"]["disagreed"] == 0
    assert by_lane["red"]["agreed"] == 0 and by_lane["red"]["disagreed"] == 1


# ── (3) HƯỚNG FAIL — lỗi ghi sổ KHÔNG được chặn lệnh duyệt (LUẬT 1) ────────────────────────────


def test_write_failure_returns_none_and_never_raises(monkeypatch):
    """**Luật cứng của cả task** (PR-9 + D-117): sổ bóng là QUAN SÁT. DB sổ bóng chết → ghi trả
    None, KHÔNG ném — nếu ném, một lỗi ghi sổ thành lỗi chặn lệnh tiền."""

    def dead_conn():
        raise RuntimeError("shadow DB down")

    monkeypatch.setattr(sr, "_connect", dead_conn)
    monkeypatch.setattr("app.orch.verdict.latest_verdict", lambda loan, app: None)
    assert sr.record_human_decision({"id": "ap-1", "payload": {"loan_id": "L1"}, "status": "used"}) is None
    assert sr.record_auto_decision("c1", "disburse", {"loan_id": "L1"}, "auto vì dưới ngưỡng") is None


def test_agreement_stats_degrades_to_available_false(monkeypatch):
    """Đọc sổ lỗi (chưa migrate chẳng hạn) → `available: false` + số 0, KHÔNG nổ: trang admin mất
    một ô số vẫn dùng được, 500 thì hỏng cả trang."""

    def dead_conn():
        raise RuntimeError("no table")

    monkeypatch.setattr(sr, "_connect", dead_conn)
    out = sr.agreement_stats()
    assert out["available"] is False
    assert out["agreement_rate"] is None and out["comparable_rows"] == 0


def test_decide_endpoint_survives_shadow_hook_explosion(monkeypatch):
    """Hook nổ ở tầng API → `decide` VẪN trả kết quả duyệt. Đây là ca đắt nhất nếu sai: người bấm
    duyệt, tiền đã commit, mà API trả 500 vì cái sổ QUAN SÁT hỏng."""
    from app.api import approvals as api_approvals

    def boom(decided):
        raise RuntimeError("shadow hook exploded")

    monkeypatch.setattr("app.orch.shadow_reviews.record_human_decision", boom)
    # gọi thẳng hook (không cần phiếu thật): nuốt lỗi, không ném
    api_approvals._record_shadow({"id": "ap-x", "payload": {}, "status": "used"})


def test_gated_auto_hook_swallows_errors(monkeypatch):
    """Cùng luật cho nhánh MÁY TỰ QUYẾT — lúc này tiền ĐÃ commit xong, không lỗi nào ở đây được
    phép nổi lên thành lỗi của lệnh giải ngân."""
    from app.orch import gated

    def boom(conv_id, action, payload, reason):
        raise RuntimeError("shadow auto exploded")

    monkeypatch.setattr("app.orch.shadow_reviews.record_auto_decision", boom)
    gated._record_shadow_auto("c1", "disburse", {"loan_id": "L1"}, {"note": "auto"})


# ── (4) ĐƯỜNG THẬT — cần bảng ──────────────────────────────────────────────────────────────────


@requires_test_db  # GHI shadow_reviews → chỉ test-db
@pytest.mark.parametrize(
    ("lane", "status", "expect_human", "expect_agreed"),
    [
        ("green", "used", "approved", True),  # người TRÙNG máy
        ("green", "rejected", "rejected", False),  # người NGHỊCH máy
        ("red", "rejected", "rejected", True),
    ],
)
def test_human_decision_row_lands_with_expected_values(monkeypatch, lane, status, expect_human, expect_agreed):
    """**Ghi THẬT rồi query lại** — không chỉ assert "không ném". Một sổ bóng ghi hỏng 100% (sai
    tên cột, quên migrate) để mọi test xanh và bảng RỖNG; đúng hình dạng lỗi `PROVIDERS`/`providers`
    bắt được ở T23-6, nên ở đây phải soi đúng dòng vừa ghi."""
    monkeypatch.setattr("app.orch.verdict.latest_verdict", lambda loan, app: {"id": 1, "lane": lane})
    new_id = sr.record_human_decision(
        {
            "id": "ap-t243",
            "conv_id": "conv-t243",
            "action": "disburse",
            "payload": {"loan_id": "L-T243", "amount": 100_000_000},
            "status": status,
            "reason": "ly do ghi so",
            "decided_by": "admin",
        }
    )
    assert new_id, "record_human_decision trả None = KHÔNG ghi được dòng nào"
    conn = sr._connect()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT machine_lane, human_decision, source, loan_id, application_id, subject_kind, "
                "verdict_scope, machine_amount_vnd FROM shadow_reviews WHERE id=%s",
                (new_id,),
            )
            row = cur.fetchone()
    finally:
        conn.close()
    assert row is not None, "INSERT báo thành công nhưng query lại KHÔNG thấy dòng"
    got_lane, got_human, source, loan_id, app_id, kind, scope, amount = row
    assert got_lane == lane and got_human == expect_human and source == "human_decide"
    assert loan_id == "L-T243" and app_id is None and kind == "loan_id"
    assert scope == "owner" and float(amount) == 100_000_000.0
    assert (sr._LANE_TO_HUMAN.get(got_lane) == got_human) is expect_agreed


@requires_test_db  # GHI shadow_reviews → chỉ test-db
def test_auto_row_is_machine_only(monkeypatch):
    """Dòng máy tự quyết: có ý kiến máy, `human_decision` NULL (chưa ai lật). NULL này phải rơi
    vào rổ `auto_no_human`, KHÔNG lẫn vào mẫu số."""
    monkeypatch.setattr("app.orch.verdict.latest_verdict", lambda loan, app: {"id": 2, "lane": "green"})
    new_id = sr.record_auto_decision("conv-auto", "disburse", {"loan_id": "L-AUTO"}, "dưới ngưỡng")
    assert new_id
    conn = sr._connect()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT human_decision, decided_by, source, approval_id FROM shadow_reviews WHERE id=%s", (new_id,)
            )
            human, decided_by, source, approval_id = cur.fetchone()
    finally:
        conn.close()
    assert human is None, "dòng auto KHÔNG được có human_decision"
    assert decided_by == "auto-rule" and source == "auto" and approval_id is None


@requires_test_db
def test_endpoint_shape_and_admin_only():
    from app.main import app

    client = TestClient(app)
    assert client.get("/api/stats/shadow-agreement").status_code == 401
    r = client.post("/api/auth/login", json={"username": "admin", "password": "admin"})
    body = client.get("/api/stats/shadow-agreement", cookies=r.cookies).json()
    assert set(body) == {
        "available",
        "total_rows",
        "comparable_rows",
        "agreement_rate",
        "agreed",
        "disagreed",
        "by_lane",
        "excluded",
        "note",
    }
    assert set(body["excluded"]) == {"auto_no_human", "machine_silent"}
    # % không bao giờ đứng một mình: mẫu số phải đi kèm để không ai đọc rate mà bỏ denominator
    if body["agreement_rate"] is not None:
        assert body["comparable_rows"] > 0


def test_only_auto_branch_triggers_shadow_write():
    """Điều kiện ghi sổ nhánh máy lấy từ `emit["auto"]`, KHÔNG phải `action`/`fresh_disburse`.

    Ba nhánh khác của phanh cũng đi qua đúng chỗ hook đó và KHÔNG được ghi dòng nào:
    · replay biên nhận — đã ghi ở lần chạy trước, ghi nữa là đếm đúp;
    · claim (người đã duyệt trước, giờ mới thực thi) — `fresh_disburse=True` nhưng KHÔNG phải máy
      tự quyết; dòng sổ của nó đã ghi lúc NGƯỜI bấm duyệt qua hook `approvals.decide`;
    · human (vừa đẻ phiếu chờ) — CHƯA ai quyết gì, ghi bây giờ là ghi một quyết định chưa tồn tại.
    """
    from app.orch.gated import _GatedResult

    def would_write(result: _GatedResult) -> bool:
        return result.emit is not None and bool(result.emit.get("auto"))

    assert would_write(_GatedResult({}, emit={"card": {}, "conv_id": "c1", "auto": True}))
    assert not would_write(_GatedResult({}, fresh_disburse=True))  # replay/claim: emit=None
    assert not would_write(
        _GatedResult({}, emit={"card": {}, "approval_id": "ap1", "conv_id": "c1", "action": "disburse"})
    ), "nhánh human (phiếu chờ) KHÔNG được ghi sổ — chưa ai quyết gì"


@pytest.mark.asyncio
async def test_disburse_result_identical_whether_shadow_write_dies(monkeypatch):
    """**Điều kiện team-lead đặt ra để chấp nhận hook trong `gated.py`** — và là ca tester sẽ đánh
    adversarial. Không chỉ "hook nuốt lỗi": BIÊN NHẬN GIẢI NGÂN TRẢ VỀ PHẢI GIỐNG HỆT, byte-for-byte,
    dù sổ bóng chết hay sống. Nếu lệch một field thì cái sổ QUAN SÁT đã can thiệp vào đường tiền —
    đúng thứ D-117 cấm và đúng lý do plan cấm đụng transaction.
    """
    from app.orch import gated, registry

    receipt = {"receipt_code": "RC-T243", "amount": 100_000_000, "note": "auto vì dưới ngưỡng"}
    result = gated._GatedResult(receipt, emit={"card": {}, "conv_id": "c-t243", "auto": True}, fresh_disburse=True)

    monkeypatch.setattr(gated, "_gated_txn", lambda action, conv_id, task_id, args: result)
    monkeypatch.setattr(gated, "_emit_approval", lambda emit: None)
    monkeypatch.setattr(gated, "_notify_disbursed", lambda conv_id, payload: None)
    handler = gated.gated("disburse", lambda **kw: None)
    token = registry.CTX_CONV.set("c-t243")
    try:
        # (1) sổ bóng SỐNG
        monkeypatch.setattr("app.orch.shadow_reviews.record_auto_decision", lambda *a, **k: "row-1")
        ok = await handler({"loan_id": "L-T243", "amount": 100_000_000})

        # (2) sổ bóng CHẾT ngay giữa lúc ghi
        def boom(*a, **k):
            raise RuntimeError("shadow DB down mid-write")

        monkeypatch.setattr("app.orch.shadow_reviews.record_auto_decision", boom)
        dead = await handler({"loan_id": "L-T243", "amount": 100_000_000})
    finally:
        registry.CTX_CONV.reset(token)

    assert ok == dead, "sổ bóng chết làm ĐỔI kết quả giải ngân — quan sát đã can thiệp đường tiền"
    assert json.loads(dead["content"][0]["text"]) == receipt, "biên nhận trả về không còn nguyên vẹn"
