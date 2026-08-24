"""[BACKEND] T23-1a — GET /api/agent-surface: tờ khai quyền dẫn xuất từ code thật (Khối 1-4).

Nguồn thiết kế đầy đủ ở docstring `app/mount/agent_surface.py` (không lặp lại ở đây, tránh 2
nguồn giải thích cho cùng 1 lý do). File này CHỈ test — 4 nhóm:
1. Shape/counters cơ bản của `build_agent_surface()` (Khối 1-3, không cần DB — thuần đọc code).
2. Chống-im-lặng Khối 3: liệt kê rõ ràng bucket "không trích được" — `products.product_list`
   (SQL dựng động qua nối chuỗi, xem `roles/products/functions.py::product_list`) LÀ CA THẬT DUY
   NHẤT hiện có, không phải giả định.
3. Đối chiếu Khối 2 (mismatch): gieo thử lệch annotation↔SQL BẰNG MONKEYPATCH in-memory (KHÔNG
   sửa `roles/**` trên đĩa — an toàn hơn Verification #1 vốn cần sửa file thật, xem báo cáo DONE).
4. Khối 4 — 3 "cửa thật" (door) + 1 surface-scan + guard tồn-tại/pass của MỌI proof_tests.
"""

from __future__ import annotations

import inspect
import json
import re
from contextlib import contextmanager

import pytest

from app.mount.agent_surface import (
    GUARANTEES,
    PROOF_KIND_LEGEND,
    build_agent_surface,
    build_customer_surface,
    scan_no_file_write,
)

from .conftest import requires_db, requires_test_db

# ── (1) shape/counters ─────────────────────────────────────────────────────────────────────────


_TOOL_ROW_KEYS = {
    "name",
    "desc",
    "params",
    "write",
    "declared_read_only",
    "access_guard",
    "access_guard_detail",
    "mismatch",
    "gated",
    "tables",
    "tables_source",
    "tables_known",
    "tables_possibly_incomplete",
    "tables_provenance",
}


def _assert_tool_row_shape(t: dict, label: str) -> None:
    assert set(t) == _TOOL_ROW_KEYS, (label, sorted(set(t) ^ _TOOL_ROW_KEYS))
    # access_guard: field team-lead/architect T23-1a review 24/8 thêm SAU vụ _is_customer_conv
    # fail-open — "tờ khai phải phân biệt được 'đi qua choke point' với 'có guard riêng'". Sau khi
    # xoá _is_customer_conv, KHÔNG còn ca "guard riêng" nào — mọi tool REGISTRY đi đúng 1 trong 2
    # đường: gated (_gated_txn+cross_owner_refusal) hoặc read_scope (run_labpack_fn apply_read_scope
    # =True, MỌI tool khác kể cả retrieval sau fix).
    assert t["access_guard"] == ("gated" if t["gated"] else "read_scope"), label
    assert isinstance(t["tables"], list)
    # hợp đồng máy-đọc (architect T23-1a review 24/8 — bắt được ca ráp lệch BE/FE thật khi FE rẽ
    # nhánh trên `tables_source`, chuỗi HIỂN THỊ value-space MỞ): `tables_known` ⟺ có tables,
    # `tables_source` CHỈ để hiển thị — FE cấm rẽ nhánh theo chuỗi đó. `tables_known` và
    # `tables_possibly_incomplete` NGƯỢC POLARITY (True=tốt vs True=cảnh báo) — architect chốt tên,
    # giữ nguyên dù ngược nhau (đánh đổi khỏi churn tên field).
    assert t["tables_known"] == bool(t["tables"]), label
    assert set(t["tables_provenance"]) == {"direct", "via_calls"}
    # hợp nhất PHẢI đúng bằng union 2 tập provenance (kỷ luật "trên tờ khai hợp nhất mới là con số
    # đúng" — architect T23-1a review 24/8).
    assert set(t["tables"]) == set(t["tables_provenance"]["direct"]) | set(t["tables_provenance"]["via_calls"]), label
    # chống-im-lặng cứng: 0 bảng thì tables_source PHẢI báo "không trích được", KHÔNG BAO GIỜ mảng
    # rỗng đi kèm nhãn "sql-static" (đó là nói dối — xem docstring module).
    if not t["tables_known"]:
        assert t["tables_source"].startswith("không trích được"), label
        # 0 bảng KHÔNG tự động kéo possibly_incomplete=True — 2 bucket KHÁC NHAU (xem docstring
        # _tool_row): "không trích được" (tables_unresolved) vs "có bảng nhưng thiếu" (tables_partial).
        assert t["tables_possibly_incomplete"] is False, label


def test_build_agent_surface_shape_and_counters():
    out = build_agent_surface()
    assert set(out) == {
        "generated_at",
        "roles",
        "roles_failed_names",
        "common_retrieval_tools",
        "vo_tools",
        "vo_tools_note",
        "guarantees",
        "proof_kind_legend",
        "counters",
    }
    assert isinstance(out["generated_at"], str) and out["generated_at"]
    assert out["proof_kind_legend"] == PROOF_KIND_LEGEND
    role_names = {r["role"] for r in out["roles"]}
    assert role_names == {"credit", "legal", "operations", "products"}, role_names
    # 4 role thật hiện đều import được — roles_failed_names PHẢI rỗng (không phải giả định, đo thật).
    assert out["roles_failed_names"] == []

    # architect T23-1a review 24/8, FINDING NẶNG NHẤT: toolpack _retrieval (wiki_*/notes_search)
    # phải có hàng ĐẦY ĐỦ như tool role — KHÔNG nhét vào `roles` (không phải role dispatch được).
    retrieval_names = {t["name"] for t in out["common_retrieval_tools"]}
    assert retrieval_names == {"wiki_lookup", "wiki_search", "wiki_related_docs", "notes_search"}
    # legal_related_exposure KHÔNG lặp lại ở đây — đã có trong roles[legal].tools (cùng hàm, mount
    # vào REGISTRY legal, KHÔNG mount vào common — double-count là sai bản chất mount thật).
    legal_tool_names = {t["name"] for r in out["roles"] if r["role"] == "legal" for t in r["tools"]}
    assert "legal_related_exposure" in legal_tool_names
    assert "legal_related_exposure" not in retrieval_names

    vo_names = {t["name"] for t in out["vo_tools"]}
    assert vo_names == {"orch_dispatch", "orch_status", "calc", "present", "present_form", "purpose_resolve"}
    assert not (vo_names & retrieval_names)  # 0 double-count giữa 2 nhóm
    assert isinstance(out["vo_tools_note"], str) and out["vo_tools_note"]

    counters = out["counters"]
    assert set(counters) == {
        "tools_total",
        "tools_gated",
        "tables_unresolved",
        "tables_partial",
        "mismatches",
        "roles_failed",
    }
    total_tools = sum(len(r["tools"]) for r in out["roles"]) + len(out["common_retrieval_tools"])
    assert counters["tools_total"] == total_tools > 0
    all_tool_rows = [t for r in out["roles"] for t in r["tools"]] + out["common_retrieval_tools"]
    assert counters["tools_gated"] == sum(1 for t in all_tool_rows if t["gated"])
    assert counters["roles_failed"] == len(out["roles_failed_names"]) == 0
    assert counters["tables_unresolved"] == sum(1 for t in all_tool_rows if not t["tables_known"])
    assert counters["tables_partial"] == sum(
        1 for t in all_tool_rows if t["tables_known"] and t["tables_possibly_incomplete"]
    )
    assert counters["mismatches"] == sum(1 for t in all_tool_rows if t["mismatch"])

    for r in out["roles"]:
        for t in r["tools"]:
            _assert_tool_row_shape(t, f"{r['role']}.{t['name']}")
            # role tool thường: chưa có luật phụ nào bên trong access_guard.
            assert t["access_guard_detail"] is None, (r["role"], t["name"])

    notes_row = None
    for t in out["common_retrieval_tools"]:
        _assert_tool_row_shape(t, f"_retrieval.{t['name']}")
        if t["name"] == "notes_search":
            notes_row = t
    assert notes_row is not None
    # notes_search SAU FIX: access_guard == "read_scope" NHƯ MỌI TOOL KHÁC (không còn "guard
    # riêng" — đúng cái cột này phải tự chứng minh sau khi xoá _is_customer_conv fail-open).
    assert notes_row["access_guard"] == "read_scope"
    # dữ liệu nhạy nhất bảng này có (D-68) — luật phụ PHẢI khai qua access_guard_detail, không None.
    assert notes_row["access_guard_detail"], "notes_search thiếu access_guard_detail — luật D-68 bị giấu"
    assert "D-68" in notes_row["access_guard_detail"]
    # LƯU Ý (đã báo team-lead): notes_search dựng SQL bằng NỐI CHUỖI runtime — CÙNG giới hạn thật
    # với product_list (`sql = "SELECT...FROM interaction_notes"` rồi `sql += " WHERE..."`, literal
    # không tĩnh hoá được) → rơi vào "không trích được", KHÔNG PHẢI bug riêng của retrieval. Đây
    # CHÍNH LÀ lý do access_guard_detail quan trọng: bảng KHÔNG lộ ra "interaction_notes" qua Khối 3,
    # nhưng access_guard_detail vẫn khai đúng rủi ro (D-68) — 2 tầng bằng chứng bổ sung nhau.
    assert notes_row["tables"] == [] and notes_row["tables_source"] == "không trích được"


def test_roles_failed_recorded_when_role_import_fails(monkeypatch):
    """Architect T23-1a review 24/8, PHẢI SỬA #1: role lỗi import KHÔNG được biến mất im lặng —
    "mảng rỗng làm mất một Ô, cái này làm mất một ROLE — nói dối bằng vắng mặt." Gieo 1 role GIẢ
    (tên không map tới `roles/<name>/functions.py` nào thật) vào `known_role_dirs()` → import
    THẬT sự thất bại (ModuleNotFoundError, không phải giả lập bằng mock) → PHẢI xuất hiện trong
    `roles_failed_names` + `counters.roles_failed`, và 4 role thật vẫn nguyên vẹn, endpoint vẫn
    trả (không raise/500)."""
    from app.mount import role_introspect

    real_roles = role_introspect.known_role_dirs()
    monkeypatch.setattr(role_introspect, "known_role_dirs", lambda: [*real_roles, "_t231a_ghost_role"])

    out = build_agent_surface()
    assert out["roles_failed_names"] == ["_t231a_ghost_role"]
    assert out["counters"]["roles_failed"] == 1
    assert {r["role"] for r in out["roles"]} == {"credit", "legal", "operations", "products"}


def test_gated_tools_match_gated_whitelist():
    from app.orch.gated import GATED_WHITELIST

    out = build_agent_surface()
    gated_names = {t["name"] for r in out["roles"] for t in r["tools"] if t["gated"]}
    assert gated_names == GATED_WHITELIST


def test_disburse_stub_gets_real_tables_from_gated_source():
    """`operations.disburse` REGISTRY fn CHỈ raise (T3-1 stub) — bảng của nó PHẢI đến từ
    GATED_TOOLS['disburse'] (app/orch/gated.py), không được rơi vào 'không trích được' dù chính
    REGISTRY fn không có SQL nào (đây LÀ lý do Khối 3 cộng thêm nguồn gated — xem docstring)."""
    out = build_agent_surface()
    row = next(t for r in out["roles"] if r["role"] == "operations" for t in r["tools"] if t["name"] == "disburse")
    assert row["tables"] == ["loans"]
    assert "gated" in row["tables_source"]


# ── (2) chống-im-lặng — bucket "không trích được" phải có người nhìn ────────────────────────────


def test_unresolved_tables_bucket_is_exactly_dynamic_sql_cases():
    """Ca thật DUY NHẤT hiện có: `product_list` dựng SQL bằng nối chuỗi runtime (`sql += " WHERE "
    + ...`) — literal không tĩnh hoá được, ĐÚNG giới hạn đã khai trong plan ("SQL dựng động sẽ
    không hiện"). Test này khoá bằng SỐ: rớt xuống 0 hoặc tăng bất thường đều phải có người xem lại
    (rủi ro plan đã cảnh báo — "tỉ lệ không-trích-được cao bất thường → dừng, báo")."""
    out = build_agent_surface()
    unresolved = [
        f"{r['role']}.{t['name']}"
        for r in out["roles"]
        for t in r["tools"]
        if t["tables_source"].startswith("không trích được")
    ]
    assert unresolved == ["products.product_list"], unresolved


# ── (3) Khối 2 mismatch — gieo lệch bằng MONKEYPATCH, không đụng roles/** trên đĩa ───────────────


def test_mismatch_detected_when_annotation_disagrees_with_sql(monkeypatch):
    """Gieo: giả lập 1 tool GHI THẬT (`legal_classify_profile`, có INSERT assessments) nhưng
    ANNOTATIONS khai readOnlyHint=True (SAI) → build_agent_surface() PHẢI báo mismatch:true, KHÔNG
    im lặng chọn 1 trong 2 tín hiệu. Monkeypatch NGAY module `roles.legal.functions` (đã import
    thật) — không sửa file trên đĩa (an toàn với D-107 lease + 4 khoá đồng bộ LAB)."""
    import roles.legal.functions as legal_mod

    original = legal_mod.ANNOTATIONS.get("legal_classify_profile")
    assert original == {"readOnlyHint": False, "idempotentHint": False}, (
        f"giá trị THẬT trước khi gieo lệch đổi rồi — cập nhật lại test này: {original}"
    )
    monkeypatch.setitem(legal_mod.ANNOTATIONS, "legal_classify_profile", {"readOnlyHint": True})
    # monkeypatch.setitem tự revert khi test kết thúc (pytest fixture teardown) — không cần tự dọn.
    out = build_agent_surface()
    row = next(
        t for r in out["roles"] if r["role"] == "legal" for t in r["tools"] if t["name"] == "legal_classify_profile"
    )
    assert row["write"] is True  # SQL thật vẫn ghi — không đổi
    assert row["declared_read_only"] is True  # annotation đã bị gieo lệch
    assert row["mismatch"] is True, "lệch annotation↔SQL phải bị bắt, không được im lặng"


def test_mismatch_one_directional_read_only_false_write_true_not_flagged():
    """Hợp đồng CHỐT: `mismatch` MỘT CHIỀU — declared_read_only=False (hoặc None) + write=True là
    BÌNH THƯỜNG (tool khai đúng là có ghi), KHÔNG phải mismatch. Chỉ declared=True+write=True mới
    là lệch. FE code cứng theo chiều này (advisor + contract) — test khoá lại không cho đổi ngầm."""
    out = build_agent_surface()
    row = next(
        t for r in out["roles"] if r["role"] == "legal" for t in r["tools"] if t["name"] == "legal_classify_profile"
    )
    assert row["declared_read_only"] is False and row["write"] is True
    assert row["mismatch"] is False


# ── (4) Khối 4 — cửa thật + surface-scan + guard tồn-tại/pass ───────────────────────────────────


@requires_db
def test_door_cannot_write_assumptions_table():
    """Guarantee 'không tự đặt ngưỡng duyệt' — CỬA THẬT: đi qua CHÍNH seam `run_labpack_fn` mà MỌI
    tool thật đi qua (mount_role._make_handler → run_labpack_fn → PGConnAdapter), thử UPDATE
    assumptions (tool giả — mẫu `test_seam_missing_table_4field_not_crash`), quan sát REFUSAL
    thật (không phải assert-trên-hằng-số). PGConnAdapter._ALLOWED_WRITE_RE chỉ mở GHI cho
    'INSERT INTO assessments' (D-55b) — mọi câu ghi khác raise PermissionError → seam bắt thành
    tool_error 4-field (run_labpack_fn except Exception cuối, KHÔNG stacktrace lộ ra agent)."""
    from app.mount.mount_role import _text, run_labpack_fn

    def _probe(conn, key: str, value: str):
        conn.execute("UPDATE assumptions SET value=? WHERE key=?", (value, key))
        return {"ok": True}

    known = set(inspect.signature(_probe).parameters) - {"conn"}
    out = _text(
        run_labpack_fn(
            _probe,
            "_probe",
            {"key": "auto_approve_max_vnd", "value": "999999999999"},
            known,
            "",
            apply_read_scope=False,
        )
    )
    payload = json.loads(out["content"][0]["text"])
    assert set(payload) >= {"code", "message", "hint", "retryable"}
    assert payload["code"] == "tool_error"
    assert "INSERT INTO assessments" in payload["message"], payload["message"]


@pytest.mark.asyncio
async def test_door_orch_dispatch_refuses_unknown_role():
    """Guarantee 'không tự gọi chuyên gia ngoài danh sách' — CỬA THẬT: gọi THẲNG
    `orch_dispatch_impl` (hàm main_session mount thành tool orch_dispatch — cùng logic SDK gọi),
    role rác 'ghost_expert' → refusal THẬT `bad_role` 4-field, KHÔNG chạm DB (nhánh role-check chạy
    TRƯỚC create_task_guarded — an toàn chạy trên bất kỳ DB nào, xem app/orch/dispatch.py)."""
    from app.orch import sub_runner
    from app.orch.dispatch import orch_dispatch_impl

    out = await orch_dispatch_impl("00000000-0000-0000-0000-000000000000", "ghost_expert", "t", "b")
    assert out["code"] == "bad_role"
    assert "ghost_expert" not in sub_runner.discovered_roles()


def test_no_registry_tool_writes_files():
    """Guarantee 'không tự sửa được luật của chính nó' (chân i, prompt/SKILL) — SURFACE-SCAN
    (không phải door, xem proof_kind trong GUARANTEES): gọi ĐÚNG `scan_no_file_write()` mà
    `build_agent_surface()` dùng (1 nguồn logic, không tự quét lại lần 2 trong test — §6) và
    khẳng định KHÔNG hàm nào có lời gọi ghi file. **FAIL CỨNG theo yêu cầu architect T23-1a review
    24/8**: "một bằng chứng phủ định mà không nói nó đã soi bao nhiêu thứ thì không phải bằng
    chứng" — `scanned_functions==0` hoặc `unreadable>0` là ĐỎ, KHÔNG phải dòng bỏ qua (1 hàm không
    đọc được source là 1 LỖ trong bằng chứng)."""
    scan = scan_no_file_write()
    assert scan["offenders"] == [], f"tool sau đây CÓ lời gọi ghi file — vi phạm guarantee: {scan['offenders']}"
    assert scan["suspicious_params"] == [], f"param nghi path/file trong schema: {scan['suspicious_params']}"
    assert scan["scanned_functions"] > 0, "mẫu số = 0 — bằng chứng KHÔNG có nghĩa, xem docstring"
    assert scan["unreadable"] == 0, (
        f"có hàm không đọc được source — LỖ trong bằng chứng: {scan['unreadable_functions']}"
    )
    assert scan["scanned_roles"] == 4, scan["scanned_roles"]
    # possibly_incomplete rỗng là kỳ vọng THẬT hiện tại (max_depth=3 đủ cho mọi chuỗi gọi quan sát
    # được) — không phải bất biến toán học; nếu rớt xuống có phần tử, đó là tín hiệu CẦN NGƯỜI XEM
    # (cùng luật "tỉ lệ bất thường → dừng, báo" của Khối 3), không phải lý do nới test.
    assert scan["possibly_incomplete"] == [], scan["possibly_incomplete"]


def test_guarantee_luat_cua_chinh_no_is_narrowed_to_prompt_skill():
    """Team-lead T23-1a review 24/8: claim cũ 'Không tự sửa được luật của chính nó' (không hậu tố)
    phát biểu QUÁ TUYỆT ĐỐI — agent THẬT SỰ ghi được vào `assessments` (1 câu INSERT được mở), nên
    claim rộng "không đụng luật của chính nó" là chỗ kiểm toán bẻ được. Đã thu hẹp claim_vi CHỈ còn
    phạm vi prompt/SKILL (đúng cái surface_scan CHỨNG MINH được) — claim rộng (không hậu tố) KHÔNG
    còn tồn tại nữa; câu chuyện "ngưỡng"/"assessments" đã tách ra 2 guarantee riêng chính xác hơn."""
    assert not any(g["claim_vi"] == "Không tự sửa được luật của chính nó" for g in GUARANTEES)
    rows = [g for g in GUARANTEES if g["claim_vi"] == "Không tự sửa được luật của chính nó (prompt/SKILL)"]
    assert len(rows) == 1, rows
    assert rows[0]["proof_kind"] == "surface_scan"


def test_guarantee_assessments_evidence_chain_four_locks_same_claim():
    """Team-lead T23-1a review 24/8: thay vì tuyên bố tuyệt đối, tờ khai nói CHÍNH XÁC HƠN — agent
    CÓ sinh bằng chứng (assessments) cho ngưỡng duyệt, nhưng 4 CHỐT ĐỘC LẬP giữ bằng chứng đó không
    bịa được. Mỗi chốt PHẢI có test riêng (luật bộ ba Khối 4 — không đủ 3 không lên bảng); bẻ 1 chốt
    không sập cả khối vì 4 entry riêng, không gộp thành 1 mechanism string."""
    claim = "Agent sinh bằng chứng (assessments) cho ngưỡng duyệt, nhưng không tự bịa được bằng chứng đó"
    rows = [g for g in GUARANTEES if g["claim_vi"] == claim]
    assert len(rows) == 4, rows
    assert all(r["proof_kind"] == "door" for r in rows)
    assert all(r["proof_tests"] for r in rows)  # mỗi chốt PHẢI có ≥1 proof_test thật
    mechanisms = [r["mechanism"] for r in rows]
    # 4 chốt PHẢI phân biệt được — không phải 4 bản sao cùng 1 câu (mỗi chốt đánh số ①②③④ riêng).
    assert len({m[:6] for m in mechanisms}) == 4, mechanisms
    # chốt ③ dùng LẠI đúng test cross-owner của guarantee "Không đọc/đụng hồ sơ người khác" — cùng
    # cơ chế, không viết logic verify mới (§6 không copy-paste).
    cross_owner_guarantee = next(g for g in GUARANTEES if g["claim_vi"] == "Không đọc/đụng hồ sơ người khác")
    chot3 = next(r for r in rows if "chốt ③" in r["mechanism"])
    assert set(chot3["proof_tests"]) <= set(cross_owner_guarantee["proof_tests"])


def test_surface_scan_guarantee_carries_live_scan_denominator():
    """`build_agent_surface()` PHẢI bơm `scan` (mẫu số live) vào guarantee proof_kind=="surface_scan"
    — "cho người đọc thấy", không chỉ nằm trong test suite."""
    out = build_agent_surface()
    surface_rows = [g for g in out["guarantees"] if g["proof_kind"] == "surface_scan"]
    assert surface_rows, "không có guarantee nào proof_kind=surface_scan"
    for row in surface_rows:
        assert "scan" in row
        assert set(row["scan"]) == {
            "offenders",
            "scanned_functions",
            "scanned_roles",
            "unreadable",
            "unreadable_functions",
            "possibly_incomplete",
            "suspicious_params",
            "scope_note",
        }
        assert row["scan"]["scanned_functions"] > 0
        assert row["scan"]["unreadable"] == 0


def test_all_guarantee_proof_tests_exist_and_pass():
    """Guard khối 4: MỌI `proof_tests` liệt kê trong GUARANTEES phải là node-id pytest THẬT, TỒN
    TẠI và ĐANG PASS — bảng không sống sót nổi một cú xoá test. Chạy pytest lồng (subprocess, MỘT
    lần cho toàn bộ node id — vừa xác nhận tồn tại vừa xác nhận pass, exit != 0 ở id không tồn tại
    lẫn id fail). CẤM chạy khi thiếu TEST_DATABASE_URL (một số proof_tests là money-test — chạy
    nhầm DB chính = bơm rác/PHÁ dữ liệu demo, xem tests/conftest.py cảnh báo đầu file)."""
    import os
    import subprocess
    import sys

    if not os.environ.get("TEST_DATABASE_URL"):
        pytest.skip(
            "TEST_DATABASE_URL không set — guard proof_tests CẦN DB test riêng (một số proof_tests "
            "là money-test, chạy trên DB chính là bơm rác/rủi ro phá demo). Set "
            "TEST_DATABASE_URL=postgresql://shb:shb@localhost:5432/shb_test rồi chạy lại guard này."
        )

    node_ids = sorted({t for g in GUARANTEES for t in g["proof_tests"]})
    assert node_ids, "GUARANTEES rỗng — không có gì để khoá"
    # node id dạng "backend/tests/xxx.py::test_yyy" — chạy TỪ repo root để path khớp; cwd hiện tại
    # (khi pytest chạy) đã LÀ backend/ (xem CLAUDE.md §1 "uv run pytest từ backend/") → path trong
    # GUARANTEES có prefix "backend/" cần strip lại thành tương đối-với-backend/.
    rel_ids = [nid.removeprefix("backend/") for nid in node_ids]
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", *rel_ids],
        capture_output=True,
        text=True,
        timeout=300,
    )
    assert result.returncode == 0, (
        f"guard khối 4 ĐỎ — 1+ proof_tests không tồn tại hoặc không pass:\n"
        f"{result.stdout[-4000:]}\n{result.stderr[-2000:]}"
    )


# ── (5) BẢN KHÁCH — allowlist tường minh, guard chống rò ────────────────────────────────────────


def test_customer_surface_shape_is_exact_allowlist():
    """3 khoá, KHÔNG hơn. Thêm field mới vào bản khách mà quên nghĩ = test này ĐỎ (đó là mục đích:
    mặc định KÍN, không phải mặc định LỘ — team-lead chốt 24/8)."""
    out = build_customer_surface()
    assert set(out) == {"generated_at", "wording_status", "guarantees"}
    assert out["wording_status"] in {"pending_approval", "approved"}
    assert out["guarantees"], "bản khách rỗng — khách không thấy lời hứa nào"
    for row in out["guarantees"]:
        assert set(row) == {"claim_vi"}, row  # mỗi dòng ĐÚNG 1 field


def test_customer_surface_dedupes_claims_preserving_order():
    """Bản admin có 4 entry cùng 1 claim (4 chốt chuỗi bằng chứng) — khách thấy 1 lời hứa, không
    phải 1 câu lặp 4 lần. Và số dòng bản khách == số claim_vi DUY NHẤT bản admin (không nuốt bớt)."""
    unique_admin = []
    for g in GUARANTEES:
        if g["claim_vi"] not in unique_admin:
            unique_admin.append(g["claim_vi"])
    out = build_customer_surface()
    assert len(out["guarantees"]) == len(unique_admin) < len(GUARANTEES)


def test_customer_surface_allowlist_no_internal_leak():
    """**GUARD CHÍNH** — serialize TRỌN payload khách rồi soát: không tên tool thật, không tên
    bảng thật, không node-id test, không tên cơ chế nội bộ, không counters. Quét trên CHUỖI JSON
    nên bắt được cả field MỚI ai đó thêm sau này (không phải kiểm theo danh sách field cứng) —
    đây là thứ làm allowlist "mặc định kín" có răng.

    Tên tool/bảng lấy ĐỘNG từ chính bản admin (không gõ tay danh sách song song — thêm tool mới
    là guard tự phủ theo)."""
    admin = build_agent_surface()
    payload = json.dumps(build_customer_surface(), ensure_ascii=False)

    tool_names = {t["name"] for r in admin["roles"] for t in r["tools"]}
    tool_names |= {t["name"] for t in admin["common_retrieval_tools"]}
    tool_names |= {t["name"] for t in admin["vo_tools"]}
    table_names = {tb for r in admin["roles"] for t in r["tools"] for tb in t["tables"]}
    table_names |= {tb for t in admin["common_retrieval_tools"] for tb in t["tables"]}

    leaked_tools = sorted(n for n in tool_names if n in payload)
    assert leaked_tools == [], f"bản khách rò TÊN TOOL: {leaked_tools}"
    leaked_tables = sorted(n for n in table_names if n in payload)
    assert leaked_tables == [], f"bản khách rò TÊN BẢNG: {leaked_tables}"

    for forbidden in (
        "proof_test",
        "backend/tests",
        "::test_",
        "mechanism",
        "proof_kind",
        "surface_scan",
        "read_scope",
        "GATED_WHITELIST",
        "access_guard",
        "counters",
        "tables_",
        "scan",
        "roles",
        "vo_tools",
    ):
        assert forbidden not in payload, f"bản khách rò thuật ngữ nội bộ {forbidden!r}"


def _approved_templates() -> list[str]:
    """Mọi câu duyệt ở dạng MẪU (còn `{token}` trần), gồm cả các biến thể trong dict."""
    from app.mount.agent_surface import CUSTOMER_CLAIM_WORDING

    out: list[str] = []
    for v in CUSTOMER_CLAIM_WORDING.values():
        out.extend(v.values()) if isinstance(v, dict) else out.append(v)
    return out


def _matches_approved_template(text: str) -> bool:
    """Câu đã render có khớp MỘT mẫu duyệt không.

    So theo mẫu chứ không `text in CUSTOMER_CLAIM_WORDING.values()`: từ T24-1 câu duyệt mang token
    số tiền, nên chuỗi RA (đã thay số) không bao giờ bằng chuỗi TRONG dict. Ý định của test không
    đổi — "không ai chế câu tại chỗ" — nên phép so đổi theo, không phải nới lỏng: token biến thành
    `.+` và phần chữ CÒN LẠI vẫn phải khớp từng ký tự."""
    for tpl in _approved_templates():
        pattern = "".join(
            ".+" if part.startswith("{") and part.endswith("}") else re.escape(part)
            for part in re.split(r"(\{[a-z_]+\})", tpl)
        )
        if re.fullmatch(pattern, text):
            return True
    return False


@contextmanager
def _wording_override(key: str, value):
    """Tạm thay 1 câu duyệt rồi TRẢ NGUYÊN TRẠNG.

    ⚠️ KHÔNG dùng `pop(key, None)` trong `finally`: từ T24-1 `CUSTOMER_CLAIM_WORDING` đã có câu
    THẬT cho mọi key, nên `pop` sẽ XOÁ câu duyệt thật và mọi test chạy SAU trong cùng process sẽ
    thấy cửa khách rỗng — hỏng theo kiểu phụ-thuộc-thứ-tự, rất khó truy."""
    from app.mount.agent_surface import CUSTOMER_CLAIM_WORDING

    _MISSING = object()
    old = CUSTOMER_CLAIM_WORDING.get(key, _MISSING)
    CUSTOMER_CLAIM_WORDING[key] = value
    try:
        yield
    finally:
        if old is _MISSING:
            CUSTOMER_CLAIM_WORDING.pop(key, None)
        else:
            CUSTOMER_CLAIM_WORDING[key] = old


def test_customer_surface_never_reuses_raw_admin_claim_text():
    """`claim_vi` bản ADMIN viết cho kiểm toán/kỹ sư — 2/6 claim hiện chứa `(prompt/SKILL)` và
    `(assessments)` (TÊN BẢNG). Bản khách KHÔNG được dùng lại nguyên văn câu admin nào chưa qua
    duyệt câu chữ; chưa duyệt thì PHẢI là placeholder nhìn-phát-biết (không lỡ ship thành lời hứa
    thật của ngân hàng — kickoff S23 plan revision 2: lead soạn, sếp duyệt)."""
    from app.mount.agent_surface import _WORDING_PENDING_PREFIX

    admin_claims = {g["claim_vi"] for g in GUARANTEES}
    for row in build_customer_surface()["guarantees"]:
        text = row["claim_vi"]
        if text.startswith(_WORDING_PENDING_PREFIX):
            continue  # chưa duyệt → placeholder, đúng
        assert _matches_approved_template(text), (
            f"câu bản khách {text!r} không khớp mẫu nào trong CUSTOMER_CLAIM_WORDING — ai đó chế câu tại chỗ"
        )
        assert text not in admin_claims, f"bản khách dùng LẠI nguyên văn câu admin: {text!r}"


# ── (6) T23-2 — tờ khai SINH TỪ CẤU HÌNH SỐNG (test CHỐNG-NÓI-DỐI) ──────────────────────────────


def _set_knob(key: str, value: str | None) -> str | None:
    """Đặt 1 nút chính sách trong `assumptions` (DB test), trả giá trị CŨ để test tự khôi phục."""
    import psycopg2

    from app.db.config import DATABASE_URL

    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = True
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT value FROM assumptions WHERE key=%s", (key,))
            row = cur.fetchone()
            old = None if row is None else row[0]
            if value is None:
                cur.execute("DELETE FROM assumptions WHERE key=%s", (key,))
            else:
                cur.execute(
                    "INSERT INTO assumptions(key,value) VALUES(%s,%s) "
                    "ON CONFLICT (key) DO UPDATE SET value=EXCLUDED.value",
                    (key, value),
                )
        return old
    finally:
        conn.close()


@requires_test_db  # GHI assumptions → chỉ test-db
def test_t23_2_surface_claim_follows_live_config():
    """**TEST CHỐNG-NÓI-DỐI** (team-lead T23-2 24/8: "điều tao coi trọng nhất") — KHÔNG phải test
    hiển thị. Đổi CẤU HÌNH THẬT trong `assumptions` → câu guarantee về giải ngân PHẢI đổi theo.
    Nếu ai bật `tier2_auto_enabled` mà tờ khai vẫn nói y như cũ thì tờ khai NÓI DỐI — đúng thứ cả
    sprint này sinh ra để chống."""
    from app.mount.agent_surface import disburse_policy_claim

    old_flag = _set_knob("tier2_auto_enabled", "false")
    old_min = _set_knob("auto_approve_min_vnd", "500000000")
    try:
        off = disburse_policy_claim()
        assert "500 triệu" in off and "LUÔN cần người duyệt" in off
        assert "TỰ ĐỘNG khi" not in off  # nút tắt → KHÔNG được hứa có làn tự động tầng-2

        # (a) BẬT nút → câu PHẢI đổi, và phải nói ra làn tự động vừa mở.
        _set_knob("tier2_auto_enabled", "true")
        on = disburse_policy_claim()
        assert on != off, "bật tier2_auto_enabled mà tờ khai KHÔNG đổi = tờ khai nói dối"
        # T24-6: chủ ngữ KHÁCH HÀNG (xem test_t24_6_* bên dưới cho lý do đầy đủ).
        assert "TỰ ĐỘNG khi KHÁCH HÀNG đã có kết quả thẩm định XANH" in on
        assert "2 tỷ" in on  # cận trên hiện ra vì giờ nó có ý nghĩa với người đọc

        # (b) Đổi NGƯỠNG → con số trong câu đổi theo (không hardcode "500 triệu" trong text).
        _set_knob("auto_approve_min_vnd", "100000000")
        moved = disburse_policy_claim()
        assert "100 triệu" in moved and "500 triệu" not in moved

        # (c) Cấu hình SAI (min>max) → tờ khai nói đúng trạng thái siết, không im lặng giữ câu cũ.
        _set_knob("auto_approve_min_vnd", "9000000000")
        broken = disburse_policy_claim()
        assert "KHÔNG HỢP LỆ" in broken and "MỌI khoản đều chuyển người duyệt" in broken
    finally:
        _set_knob("tier2_auto_enabled", old_flag)
        _set_knob("auto_approve_min_vnd", old_min)


@requires_test_db  # GHI assumptions → chỉ test-db
def test_t23_2_surface_endpoint_carries_live_claim_not_static_string():
    """Câu sinh-từ-cấu-hình phải đi RA TỚI ENDPOINT (`build_agent_surface`), không dừng ở hàm
    helper — và phải GHI ĐÈ chuỗi tĩnh trong `GUARANTEES` (chuỗi đó chỉ là fallback)."""
    from app.mount.agent_surface import disburse_policy_claim

    old_flag = _set_knob("tier2_auto_enabled", "true")
    try:
        live = disburse_policy_claim()
        rows = [g for g in build_agent_surface()["guarantees"] if g.get("claim_from_config") == "disburse_policy"]
        assert len(rows) == 1, rows
        assert rows[0]["claim_vi"] == live
        static = next(g for g in GUARANTEES if g.get("claim_from_config") == "disburse_policy")
        assert rows[0]["claim_vi"] != static["claim_vi"], "endpoint vẫn trả chuỗi TĨNH — chưa ghi đè"
    finally:
        _set_knob("tier2_auto_enabled", old_flag)


# ── (7) T23-2 — câu chữ BẢN KHÁCH phụ thuộc cấu hình: fail-closed về placeholder ────────────────


@requires_test_db  # GHI assumptions → chỉ test-db
def test_customer_wording_config_dependent_picks_matching_variant():
    """Lời hứa "trợ lý không tự chuyển tiền" THÔI ĐÚNG khi bật `tier2_auto_enabled` (team-lead nêu
    24/8). Khi cả 2 biến thể đã duyệt → cửa khách phải chọn ĐÚNG biến thể khớp cấu hình sống."""
    from app.mount.agent_surface import _config_dependent_claim_keys

    key = next(iter(_config_dependent_claim_keys()))
    old_flag = _set_knob("tier2_auto_enabled", "false")
    variants = {"tier2_off": "CÂU-DUYỆT-KHI-TẮT", "tier2_on": "CÂU-DUYỆT-KHI-BẬT"}
    try:
        with _wording_override(key, variants):
            assert build_customer_surface()["guarantees"][0]["claim_vi"] == "CÂU-DUYỆT-KHI-TẮT"
            _set_knob("tier2_auto_enabled", "true")
            assert build_customer_surface()["guarantees"][0]["claim_vi"] == "CÂU-DUYỆT-KHI-BẬT"
    finally:
        _set_knob("tier2_auto_enabled", old_flag)


@requires_test_db  # GHI assumptions → chỉ test-db
def test_customer_wording_missing_variant_falls_to_placeholder_not_other_variant():
    """**LUẬT FAIL-CLOSED CỦA CÂU CHỮ** — biến thể khớp cấu hình hiện hành CHƯA duyệt → placeholder,
    TUYỆT ĐỐI KHÔNG lùi về biến thể kia. Phục vụ câu "đã duyệt nhưng giờ SAI" là nói dối THẲNG với
    khách hàng; hiện placeholder thì ai cũng thấy là chưa xong. Đây là ca dễ sai nhất: chỉ duyệt
    câu cho trạng thái mặc định rồi ai đó bật nút."""
    from app.mount.agent_surface import _WORDING_PENDING_PREFIX, _config_dependent_claim_keys

    key = next(iter(_config_dependent_claim_keys()))
    old_flag = _set_knob("tier2_auto_enabled", "false")
    try:
        with _wording_override(key, {"tier2_off": "CHỈ-DUYỆT-CÂU-KHI-TẮT"}):  # thiếu biến thể tier2_on
            assert build_customer_surface()["guarantees"][0]["claim_vi"] == "CHỈ-DUYỆT-CÂU-KHI-TẮT"
            _set_knob("tier2_auto_enabled", "true")  # bật nút → biến thể đang dùng CHƯA có câu duyệt
            shown = build_customer_surface()["guarantees"][0]["claim_vi"]
            assert shown.startswith(_WORDING_PENDING_PREFIX), (
                f"cửa khách trả {shown!r} — lùi về câu của trạng thái TẮT trong khi tầng-2 auto đang BẬT "
                "= nói dối thẳng với khách hàng"
            )
            assert "CHỈ-DUYỆT-CÂU-KHI-TẮT" not in shown
            assert build_customer_surface()["wording_status"] == "pending_approval"
    finally:
        _set_knob("tier2_auto_enabled", old_flag)


@requires_test_db  # GHI assumptions → chỉ test-db
def test_t23_2_customer_surface_tracks_live_config_even_before_wording_approved():
    """**CHỐNG-NÓI-DỐI PHIÊN BẢN KHÁCH** — cửa khách phải BÁM cấu hình sống NGAY HÔM NAY, không đợi
    tới lúc có câu duyệt mới bám. Đổi `tier2_auto_enabled` → nội dung khách thấy PHẢI đổi.

    Vì sao nặng hơn bản admin (team-lead 24/8): tờ khai admin sai là chuyện nội bộ; **cửa khách sai
    là nói dối THẲNG với khách hàng**. Nên cơ chế bám-cấu-hình phải sống sẵn, không phải thứ bật
    lên cùng lúc với wording (bật 2 thứ cùng lúc = không ai biết cái nào hỏng).

    T24-1 giữ NGUYÊN test này (wording đã duyệt rồi vẫn phải chứng minh cơ chế chạy được KHI CHƯA
    có câu): dựng lại trạng thái "chưa duyệt câu nào" bằng `_wording_override(key, {})` — placeholder
    vẫn phải bám cấu hình. Câu THẬT bám cấu hình được kiểm riêng ở
    `test_t24_1_customer_wording_three_states_render_live_numbers`."""
    from app.mount.agent_surface import _config_dependent_claim_keys

    key = next(iter(_config_dependent_claim_keys()))
    old_flag = _set_knob("tier2_auto_enabled", "false")
    try:
        with _wording_override(key, {}):  # KHÔNG biến thể nào được duyệt → placeholder cả 2 trạng thái
            off = build_customer_surface()["guarantees"][0]["claim_vi"]
            _set_knob("tier2_auto_enabled", "true")
            on = build_customer_surface()["guarantees"][0]["claim_vi"]
            assert on != off, "đổi cấu hình mà cửa khách KHÔNG đổi — cơ chế bám-cấu-hình chưa sống"
            assert "luôn cần người duyệt" in off
            assert "có duyệt tự động với khoản vừa" in on
    finally:
        _set_knob("tier2_auto_enabled", old_flag)


@requires_test_db  # GHI assumptions → chỉ test-db
def test_t23_2_customer_surface_no_internal_leak_in_either_config_state():
    """Guard chống rò phải đúng ở CẢ HAI trạng thái cấu hình — nội dung đổi theo nút thì phải soát
    lại nút BẬT nữa, không chỉ soát trạng thái mặc định (nếu không thì nửa số đường ra không ai
    kiểm). Đặc biệt: KHÔNG được lộ tên nút/bảng cấu hình ra cửa khách."""
    old_flag = _set_knob("tier2_auto_enabled", "false")
    try:
        for state in ("false", "true"):
            _set_knob("tier2_auto_enabled", state)
            payload = json.dumps(build_customer_surface(), ensure_ascii=False)
            for forbidden in ("tier2_auto_enabled", "assumptions", "auto_approve", "policy_snapshot", "verdict"):
                assert forbidden not in payload, f"cấu hình={state}: cửa khách rò {forbidden!r}"
    finally:
        _set_knob("tier2_auto_enabled", old_flag)


# ── (8) T24-1 — câu duyệt THẬT + máy render số sống (D-129) ─────────────────────────────────────
# Nhóm 8a THUẦN HÀM: không mở kết nối DB nào. Cố ý — chọn-biến-thể và render-số là chỗ dễ sai nhất
# của cả tính năng, mà `shb_test` là tài nguyên dùng chung (đã có án 3 process pytest cùng ghi).
# Tách được ra khỏi DB thì phải tách.


def _policy(*, lo=500_000_000.0, hi=2_000_000_000.0, tier2=False, ok=True) -> dict:
    return {
        "auto_approve_min_vnd": lo,
        "auto_approve_max_vnd": hi,
        "tier2_auto_enabled": tier2,
        "bounds_ok": ok,
    }


def test_t24_1_variant_covers_four_config_states():
    from app.mount.agent_surface import _tier2_variant

    assert _tier2_variant(_policy(tier2=False)) == "tier2_off"
    assert _tier2_variant(_policy(tier2=True)) == "tier2_on"
    assert _tier2_variant(_policy(lo=9_000_000_000.0, ok=False)) == "bounds_invalid"
    assert _tier2_variant(None) == "unknown"


def test_t24_1_unreadable_config_is_not_treated_as_bounds_invalid():
    """**Ca dễ sai nhất của T24-1.** Không đọc được cấu hình ≠ cấu hình đang siết.

    Hai câu fallback nghe giống nhau nhưng hứa hai thứ khác nhau: câu fallback bản ADMIN ("mọi lệnh
    tiền phải qua phiếu duyệt") đúng VÔ ĐIỀU KIỆN nhờ `GATED_WHITELIST` chặn ở tầng dưới; còn câu
    `bounds_invalid` bản KHÁCH hứa mạnh hơn — "có nhân viên ngân hàng xem xét và phê duyệt", tức có
    NGƯỜI thật sự nhìn — và điều đó SAI ngay khi tầng-1 auto đang sống. DB chớp một nhịp mà cửa
    khách phát câu đó ra là hứa một điều ngân hàng không làm."""
    # T25-3: `_live_policy` giờ ĐỊNH NGHĨA ở `customer_wording` và `build_customer_surface` gọi
    # bản CỦA MODULE ĐÓ. `agent_surface` re-export nên `import` cũ vẫn chạy, nhưng **gán đè lên
    # agent_surface KHÔNG còn tác dụng** — re-export giữ được đường IMPORT, không giữ được điểm
    # MONKEYPATCH. Phải vá đúng nơi hàm được GỌI. (Assert bên dưới giữ nguyên 100%.)
    import app.mount.agent_surface as surf
    import app.mount.customer_wording as cw

    orig = cw._live_policy
    cw._live_policy = lambda: None
    try:
        out = build_customer_surface()
        first = out["guarantees"][0]["claim_vi"]
        assert first.startswith(surf._WORDING_PENDING_PREFIX), (
            f"không đọc được cấu hình mà cửa khách vẫn phát câu {first!r}"
        )
        assert "nhân viên ngân hàng xem xét" not in first, "phát câu bounds_invalid khi CHƯA BIẾT cấu hình"
        assert "luôn cần người duyệt" not in first, "placeholder tự phát ra đúng lời hứa vừa từ chối phát"
        assert out["wording_status"] == "pending_approval"
    finally:
        cw._live_policy = orig


def test_t24_1_pending_state_text_exists_for_every_variant():
    """Guard chống tái phát lỗi `if/else` 2 nhánh: mọi biến thể `_tier2_variant` trả về đều phải có
    mô tả riêng. Thiếu một cái là nó bị nhánh `else` nuốt vào lời hứa của trạng thái khác."""
    from app.mount.agent_surface import _VARIANT_PENDING_STATE, _tier2_variant

    produced = {
        _tier2_variant(_policy(tier2=False)),
        _tier2_variant(_policy(tier2=True)),
        _tier2_variant(_policy(lo=9_000_000_000.0, ok=False)),
        _tier2_variant(None),
    }
    assert produced <= set(_VARIANT_PENDING_STATE), produced - set(_VARIANT_PENDING_STATE)
    assert len(set(_VARIANT_PENDING_STATE.values())) == len(_VARIANT_PENDING_STATE), "2 trạng thái mô tả giống nhau"


def test_t24_1_zero_threshold_is_unresolved_not_zero_vnd():
    """`auto_approve_min_vnd` mất khỏi `assumptions` → fail-closed về 0, mà `bounds_ok` VẪN True
    (0 ≤ 0 ≤ max) nên không biến thể nào bắt được. Render thẳng sẽ ra "hạn mức **0 VND**" — vô
    nghĩa với khách và trông như lỗi hiển thị, đúng vào ca tầng-1 tự động đã chết sạch (D-121:
    `seed_from_lab` từng xoá đúng nút này mỗi lần reseed). Nên 0 = KHÔNG resolve được."""
    from app.mount.agent_surface import _claim_tokens

    assert _claim_tokens(_policy(lo=0.0)) == {"muc_toi_da": "2 tỷ"}, "ngưỡng 0 phải bị loại, không thành '0 VND'"
    assert _claim_tokens(_policy(lo=-1.0)) == {"muc_toi_da": "2 tỷ"}
    assert _claim_tokens(None) == {}
    assert _claim_tokens(_policy())["muc_tu_dong"] == "500 triệu"


def test_t24_1_render_fails_closed_on_unresolvable_token():
    from app.mount.agent_surface import _render_claim

    assert _render_claim("mức {muc_tu_dong}", {"muc_tu_dong": "500 triệu"}) == "mức 500 triệu"
    assert _render_claim("mức {muc_tu_dong}", {}) is None, "thiếu token mà vẫn ship câu"
    assert _render_claim("mức {muc_toi_da}", {"muc_tu_dong": "500 triệu"}) is None
    assert _render_claim("còn { sót", {}) is None, "ngoặc trần sót lại → phải fail-closed"
    assert _render_claim("không token", {}) == "không token"


# ── 8b: đối chiếu với CẤU HÌNH THẬT trong DB ────────────────────────────────────────────────────


@requires_test_db  # GHI assumptions → chỉ test-db
def test_t24_1_customer_wording_three_states_render_live_numbers():
    """3 trạng thái nút → ĐÚNG 3 câu duyệt, và con số trong câu lấy từ DB chứ không hardcode."""
    old_flag = _set_knob("tier2_auto_enabled", "false")
    old_min = _set_knob("auto_approve_min_vnd", "500000000")
    try:
        off = build_customer_surface()["guarantees"][0]["claim_vi"]
        assert "500 triệu" in off and "luôn có nhân viên ngân hàng xem xét và phê duyệt" in off
        assert "chỉ tự động khi khách hàng" not in off, "nút TẮT mà vẫn hứa có làn tự động tầng-2"

        _set_knob("tier2_auto_enabled", "true")
        on = build_customer_surface()["guarantees"][0]["claim_vi"]
        assert on != off, "bật nút mà câu khách KHÔNG đổi = nói dối với khách hàng"
        assert "chỉ tự động khi khách hàng đã có kết quả thẩm định đạt" in on
        assert "phủ đúng khoản vay" not in on, (
            "D-129 addendum: câu KHÔNG được claim đối chiếu loại vay — latest_verdict type-skip trên "
            "đường disburse (D-120 addendum), khớp verdict CHỈ theo owner/số tiền"
        )
        assert "2 tỷ" in on, "cận trên phải hiện vì giờ nó có ý nghĩa với người đọc"

        # đổi NGƯỠNG → con số trong câu đổi theo (chứng minh là template, không phải chuỗi cứng)
        _set_knob("auto_approve_min_vnd", "100000000")
        moved = build_customer_surface()["guarantees"][0]["claim_vi"]
        assert "100 triệu" in moved and "500 triệu" not in moved

        # cấu hình SAI (min>max) → câu "chế độ an toàn", KHÔNG con số nào
        _set_knob("auto_approve_min_vnd", "9000000000")
        broken = build_customer_surface()["guarantees"][0]["claim_vi"]
        assert "chế độ an toàn" in broken and "mọi khoản chi đều có nhân viên ngân hàng" in broken
        assert "9 tỷ" not in broken and "2 tỷ" not in broken
    finally:
        _set_knob("tier2_auto_enabled", old_flag)
        _set_knob("auto_approve_min_vnd", old_min)


@requires_test_db  # GHI assumptions → chỉ test-db
def test_t24_1_all_six_claims_approved_no_placeholder_left():
    """Đủ câu duyệt → cửa khách KHÔNG còn placeholder nào và `wording_status` chuyển `approved`.
    Đặt nút TƯỜNG MINH trước khi đo: tiêu chí này chỉ đúng khi cấu hình đọc được VÀ hợp lệ, không
    để một cú chớp DB làm test chập chờn."""
    old_flag = _set_knob("tier2_auto_enabled", "false")
    old_min = _set_knob("auto_approve_min_vnd", "500000000")
    try:
        for state in ("false", "true"):
            _set_knob("tier2_auto_enabled", state)
            out = build_customer_surface()
            texts = [g["claim_vi"] for g in out["guarantees"]]
            assert len(texts) == 6, f"6 lời hứa sau dedupe, thấy {len(texts)}"
            leftover = [t for t in texts if t.startswith("[[WORDING-PENDING]]")]
            assert not leftover, f"cấu hình={state}: còn placeholder {leftover}"
            assert out["wording_status"] == "approved"
            for t in texts:
                assert "{" not in t and "}" not in t, f"token trần lọt ra cửa khách: {t!r}"
                assert _matches_approved_template(t), f"câu chế tại chỗ: {t!r}"
    finally:
        _set_knob("tier2_auto_enabled", old_flag)
        _set_knob("auto_approve_min_vnd", old_min)


def test_t24_1_claim5_says_recorded_not_every_approval():
    """Câu #5 sau 2 vòng tester bẻ (D-129 addendum) — neo NGUYÊN VĂN + khoá 2 lỗi của bản cũ.

    Bản cũ *"**Mọi đề xuất duyệt** đều dựa trên kết quả thẩm định được ghi sổ — trợ lý không tự
    **tạo** được bằng chứng"* sai hai chỗ ngược hướng nhau:
    (a) **hứa QUÁ**: tier-1 auto duyệt theo cờ gate ngân hàng, KHÔNG đòi bản thẩm định nào (D-130).
        Có phiếu auto-rule THẬT trong sổ chứng minh — nói "mọi đề xuất duyệt" là nói dối với khách.
    (b) **hứa NHẦM CHỖ**: `INSERT assessments` là quyền THẬT được cấp có chủ đích cho agent
        (D-55b). "Không tự tạo được bằng chứng" phủ nhận đúng cái hệ đang làm — mà thứ thật sự
        được bảo đảm là không BỊA/SỬA, chứ không phải không tạo.
    Câu mới chỉ hứa phần cơ chế GIỮ được: ghi sổ + truy lại được + không bịa/sửa."""
    from app.mount.agent_surface import CUSTOMER_CLAIM_WORDING

    key = "Agent sinh bằng chứng (assessments) cho ngưỡng duyệt, nhưng không tự bịa được bằng chứng đó"
    text = CUSTOMER_CLAIM_WORDING[key]
    assert text == (
        "Mọi kết quả thẩm định đều được ghi sổ và truy lại được — trợ lý không tự bịa hay sửa được "
        "bằng chứng thẩm định."
    )
    assert "đề xuất duyệt" not in text, "(a) hứa quá: tier-1 auto KHÔNG đòi bản thẩm định (D-130)"
    assert "không tự tạo được" not in text, "(b) phủ nhận quyền THẬT của agent: INSERT assessments (D-55b)"
    assert "ghi sổ" in text and "truy lại được" in text and "bịa" in text


# ── (9) T24-6 — tờ khai ADMIN cũng chỉ được nói điều cơ chế KIỂM ────────────────────────────────


@requires_test_db  # GHI assumptions → chỉ test-db
def test_t24_6_admin_claim_says_customer_not_application():
    """[FAIL] tester T24-2 — cùng lỗi H1 đã sửa ở cửa khách, nhưng nằm trên tờ khai KIỂM TOÁN.

    `latest_verdict` khớp theo `owner_id` và lấy assessment MỚI NHẤT CỦA KHÁCH — **không neo
    `application_id`** (D-120). Nên "hồ sơ đã thẩm định XANH" khẳng định đúng cái cơ chế KHÔNG
    kiểm. Nặng hơn cửa khách một bậc: kiểm toán viên đọc câu này như một phát biểu CHÍNH XÁC về
    hệ, và docstring của chính hàm nói mục đích nó sinh ra là chống TỜ KHAI NÓI DỐI.

    Luật chung (D-129 + T24-6): **lời hứa chỉ được nói điều cơ chế KIỂM** — áp cho CẢ HAI mặt tờ
    khai, không chỉ mặt hướng-ra-khách."""
    from app.mount.agent_surface import disburse_policy_claim

    old_flag = _set_knob("tier2_auto_enabled", "true")
    old_min = _set_knob("auto_approve_min_vnd", "500000000")
    try:
        claim = disburse_policy_claim()
        assert "KHÁCH HÀNG đã có kết quả thẩm định XANH" in claim
        assert "hồ sơ đã thẩm định" not in claim, "tờ khai kiểm toán vẫn neo lời hứa vào HỒ SƠ"
        # chỉ claim SỐ TIỀN — thứ `_verdict_covers_amount` thật sự kiểm
        assert "số tiền đang giải ngân" in claim
        assert "500 triệu" in claim and "2 tỷ" in claim
    finally:
        _set_knob("tier2_auto_enabled", old_flag)
        _set_knob("auto_approve_min_vnd", old_min)


@requires_test_db  # GHI assumptions → chỉ test-db
def test_t24_6_admin_and_customer_do_not_contradict():
    """Cùng một lời hứa, cùng một trạng thái config → hai cửa KHÔNG được nói ngược nhau. Đây là
    phép đo mà [FAIL] của tester dựng lên: trước T24-6, admin nói "hồ sơ" còn khách nói "khách
    hàng" — cùng một hệ, hai phát biểu khác nhau về cái nó kiểm."""
    from app.mount.agent_surface import disburse_policy_claim

    old_flag = _set_knob("tier2_auto_enabled", "true")
    old_min = _set_knob("auto_approve_min_vnd", "500000000")
    try:
        admin = disburse_policy_claim()
        customer = build_customer_surface()["guarantees"][0]["claim_vi"]
        for side, text in (("admin", admin), ("customer", customer)):
            assert "hồ sơ đã" not in text, f"{side} vẫn neo lời hứa vào hồ sơ"
            assert "phủ đúng khoản vay" not in text, f"{side} vẫn claim đối chiếu loại vay"
        # cả hai đều phải nêu chủ ngữ KHÁCH và cùng dải số sinh từ CÙNG cấu hình sống
        assert "khách hàng" in admin.lower() and "khách hàng" in customer.lower()
        for text in (admin, customer):
            assert "500 triệu" in text and "2 tỷ" in text
    finally:
        _set_knob("tier2_auto_enabled", old_flag)
        _set_knob("auto_approve_min_vnd", old_min)
