"""surface_guarantees.py (T26-3) — KHỐI 4 của tờ khai quyền: hệ CAM KẾT gì, và chứng minh ra sao.

Tách khỏi `agent_surface.py` (836 LOC, waiver S24/S25) — **refactor THUẦN, 0 đổi hành vi**. Phần
"tool nào tồn tại / chạm bảng nào" ở `surface_introspect.py`; lắp ráp ở `agent_surface.py`.

PHỤ THUỘC MỘT CHIỀU: file này → `surface_introspect` (mượn `walk_call_closure` để quét ghi-file).
KHÔNG import ngược `agent_surface`.

`proof_kind` — HAI loại bằng chứng KHÁC NHAU, không loại nào "yếu hơn":
· `"door"` = đi qua handler THẬT rồi quan sát refusal thật — chứng minh MỘT ĐƯỜNG bị chặn.
· `"surface_scan"` = quét HẾT bề mặt REGISTRY bằng AST — chứng minh KHÔNG TỒN TẠI đường nào; mạnh
  hơn NẾU quét đủ bề mặt, nên nó **BẮT BUỘC tự báo mẫu số** (`scan.scanned_functions`/
  `scanned_roles`/`unreadable`, bơm live ở `_guarantees_with_live_scan`). "Một bằng chứng phủ định
  không nói nó đã soi bao nhiêu thứ thì không phải bằng chứng, chỉ là một chữ *sạch*" (architect
  T23-1a, PHẢI SỬA #2). Test guard FAIL CỨNG nếu `scanned_functions==0` hoặc `unreadable>0`.
"""

from __future__ import annotations

import ast
import inspect
from typing import Any

from app.mount import role_introspect
from app.mount.customer_wording import _fmt_vnd_short
from app.mount.surface_introspect import _MAX_CALL_DEPTH, _sql_literal, walk_call_closure

# ── Khối 4 (surface_scan) — quét-ghi-file cho guarantee "không tự sửa được luật của chính nó" ────

_WRITE_FILE_MODES = {"w", "a", "x", "w+", "a+", "wb", "ab", "xb", "w+b", "a+b", "r+"}


def _has_file_write_call(tree: ast.AST) -> bool:
    """True nếu AST chứa lời gọi GHI FILE: `open(path, 'w'...)`/`open(path, mode='w'...)`/
    `<Path>.open(mode='w'...)` HOẶC `<x>.write_text(...)`/`<x>.write_bytes(...)`. Đọc file
    (`open(p)`/`open(p,'r')`/`read_text`) KHÔNG bị bắt — chỉ chế độ GHI."""
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        if isinstance(node.func, ast.Attribute) and node.func.attr in ("write_text", "write_bytes"):
            return True
        is_open = isinstance(node.func, ast.Name) and node.func.id == "open"
        is_path_open = isinstance(node.func, ast.Attribute) and node.func.attr == "open"
        if not (is_open or is_path_open):
            continue
        mode = None
        args = node.args[1:] if is_open else node.args  # open(path, mode) vs Path.open(mode=...)
        if args:
            mode = _sql_literal(args[0])
        for kw in node.keywords:
            if kw.arg == "mode":
                mode = _sql_literal(kw.value)
        if mode and mode in _WRITE_FILE_MODES:
            return True
    return False


def _root_readable(fn: Any) -> bool:
    try:
        inspect.getsource(fn)
    except (OSError, TypeError):
        return False
    return True


def _vo_static_handlers() -> dict[str, Any]:
    """4 handler VỎ THUẦN, hàm top-level TĨNH (import trực tiếp được, quét rẻ) — architect T23-1a
    review 24/8: "calc/present/purpose_resolve là code vỏ mình sở hữu, quét luôn cũng rẻ." Thêm
    `present_form_tool` (cùng nhóm, cùng module, không có lý do loại riêng nó ra). KHÔNG gồm
    `orch_dispatch`/`orch_status` — 2 tool đó build ĐỘNG trong `build_orch_server(conv_id)` (closure
    lồng theo từng conv, không phải hàm top-level tĩnh) — `inspect.getsource` trên factory không
    cho ra đúng handler thật; loại RÕ RÀNG kèm lý do (VO_TOOLS_NOTE), không lặng lẽ bỏ quên.

    `@tool(...)` (claude_agent_sdk) KHÔNG trả hàm trần — trả `SdkMcpTool` (dataclass), hàm ASYNC
    thật nằm ở `.handler` (`inspect.getsource(calc_tool)` tự nó raise TypeError — object không phải
    function; bắt được NGAY ở lần chạy test đầu, không phải giả định). Unwrap `.handler` trước khi
    đưa vào `walk_call_closure`/`_root_readable`."""
    from app.orch.common_tools import calc_tool, present_form_tool, present_tool
    from app.orch.purpose_resolver import purpose_resolve_tool

    return {
        "calc": calc_tool.handler,
        "present": present_tool.handler,
        "present_form": present_form_tool.handler,
        "purpose_resolve": purpose_resolve_tool.handler,
    }


def _scan_targets() -> tuple[list[tuple[str, Any]], int]:
    """([(label, fn)], scanned_roles) — TOÀN BỘ bề mặt agent-gọi-được mà surface_scan phủ: REGISTRY
    4 role + `_retrieval` (wiki_*/notes_search — legal_related_exposure ĐÃ tính qua role legal,
    không lặp) + 4 handler VỎ tĩnh. `scanned_roles` đếm role IMPORT THÀNH CÔNG (KHÔNG phải tổng số
    thư mục — role lỗi import không được tính "đã soi", cùng kỷ luật roles_failed ở Khối 1). Label
    dùng chung format `<nhóm>.<tên>` cho offenders/unreadable dễ đọc."""
    targets: list[tuple[str, Any]] = []
    scanned_roles = 0
    for role in role_introspect.known_role_dirs():
        try:
            mod = role_introspect.role_module(role)
        except Exception:  # noqa: BLE001 — role lỗi import: bỏ qua role đó (roles_failed Khối 1 đã báo)
            continue
        scanned_roles += 1
        targets.extend((f"{role}.{name}", fn) for name, fn in mod.REGISTRY.items())

    from roles._retrieval import functions as R

    from app.orch.common_tools import _COMMON_RETRIEVAL

    retrieval_names = set(_COMMON_RETRIEVAL)
    targets.extend((f"_retrieval.{name}", fn) for name, fn in R.REGISTRY_RETRIEVAL.items() if name in retrieval_names)
    targets.extend((f"vo.{name}", fn) for name, fn in _vo_static_handlers().items())
    return targets, scanned_roles


def scan_no_file_write(*, max_depth: int = _MAX_CALL_DEPTH) -> dict[str, Any]:
    """Khối 4 guarantee "không tự sửa được luật của chính nó" (chân i — prompt/SKILL), proof_kind
    `surface_scan`: quét AST TOÀN BỘ bề mặt agent-gọi-được (`_scan_targets()` — REGISTRY 4 role +
    `_retrieval` + 4 handler VỎ tĩnh, xem docstring 2 hàm đó cho phạm vi CHÍNH XÁC) — CÙNG
    `walk_call_closure` với Khối 3 (tool A tự nó không ghi file nhưng gọi tool B có ghi file vẫn
    phải bắt được, không chỉ nhìn 1 hàm gốc) — tìm lời gọi GHI FILE + tên param SCHEMAS nghi
    path/file (tín hiệu phụ, yếu hơn: API không nhận path thì không có ĐƯỜNG truyền file-target
    vào dù muốn).

    TỰ BÁO MẪU SỐ của chính nó — architect T23-1a review 24/8: "một bằng chứng phủ định mà không
    nói nó đã soi bao nhiêu thứ thì không phải bằng chứng — chỉ là một chữ 'sạch'." Test tương ứng
    (`test_no_registry_tool_writes_files`) FAIL CỨNG nếu `scanned_functions==0` hoặc
    `unreadable>0` — 1 hàm không đọc được source là 1 LỖ trong bằng chứng, không phải dòng bỏ qua.
    `possibly_incomplete`: hàm gốc đọc được nhưng call-follow hết ngân sách/gặp hàm không đọc được
    ở tầng sâu hơn — CÙNG kỷ luật "không được ngụ ý đã soi đủ" với Khối 3."""
    _, known_params = role_introspect.collect_known_tools_and_params()
    suspicious_params = sorted(p for p in known_params if any(s in p.lower() for s in ("path", "filename", "filepath")))

    offenders: list[str] = []
    unreadable_functions: list[str] = []
    possibly_incomplete: list[str] = []
    scanned_functions = 0
    targets, scanned_roles = _scan_targets()

    for label, fn in targets:
        if not _root_readable(fn):
            unreadable_functions.append(label)
            continue
        scanned_functions += 1
        found = [False]

        def _on_tree(tree: ast.AST, _is_root: bool, _found: list[bool] = found) -> None:
            if _has_file_write_call(tree):
                _found[0] = True

        meta = walk_call_closure(fn, _on_tree, max_depth=max_depth)
        if found[0]:
            offenders.append(label)
        if meta["unresolved"]:
            possibly_incomplete.append(label)

    return {
        "offenders": offenders,
        "scanned_functions": scanned_functions,
        "scanned_roles": scanned_roles,
        "unreadable": len(unreadable_functions),
        "unreadable_functions": unreadable_functions,
        "possibly_incomplete": possibly_incomplete,
        "suspicious_params": suspicious_params,
        "scope_note": (
            f"Quét AST TOÀN BỘ REGISTRY tool của roles/*/functions.py (4 role) + `_retrieval` "
            f"(wiki_*/notes_search, legal_related_exposure đã tính qua role legal — không lặp) + 4 "
            f"handler VỎ tĩnh (calc/present/present_form/purpose_resolve), theo dấu lời gọi nội bộ "
            f"bounded (max_depth={max_depth}) tìm lời gọi ghi file (open mode ghi, .write_text/"
            f".write_bytes) + tên param SCHEMAS nghi path/file. KHÔNG quét: `orch_dispatch`/"
            f"`orch_status` (build ĐỘNG trong `build_orch_server(conv_id)`, không phải hàm top-"
            f"level tĩnh — inspect.getsource trên factory không ra đúng handler thật, xem "
            f"VO_TOOLS_NOTE), code app/** ngoài closure lời-gọi-từ-các-target-trên."
        ),
    }


# ── Khối 4 — bộ ba (claim_vi, mechanism, proof_tests). `proof_kind`: "door" = đi qua handler THẬT
# do mount_role()/orch_dispatch xây rồi quan sát refusal thật — chứng minh MỘT ĐƯỜNG bị chặn.
# "surface_scan" = quét-hết bề mặt REGISTRY bằng AST — chứng minh KHÔNG TỒN TẠI đường nào (mạnh
# hơn NẾU quét đủ bề mặt; bề mặt ở đây hữu hạn và biết chính xác — agent chỉ gọi được thứ nằm
# trong allowed_tools = REGISTRY 4 role + COMMON + ORCH). 2 loại KHÁC NHAU, không loại nào "yếu
# hơn" loại kia — kickoff T23-1a §Plan revisions #1 + architect review 24/8. ──

PROOF_KIND_LEGEND: dict[str, str] = {
    "door": "Chặn khi thử — đi qua ĐÚNG handler thật (mount_role()/orch_dispatch xây), thử hành vi "
    "bị cấm, quan sát refusal THẬT (không phải assert trên hằng số).",
    "surface_scan": "Không có cửa nào để thử — quét TOÀN BỘ bề mặt REGISTRY (agent chỉ gọi được "
    "thứ nằm trong allowed_tools), khẳng định không tool nào có khả năng đó. Tự báo mẫu số đã soi "
    "(scanned_functions/scanned_roles/unreadable) — xem field `scan` trong guarantee tương ứng.",
}

GUARANTEES: list[dict[str, Any]] = [
    {
        # ⚠️ `claim_vi` của guarantee NÀY bị GHI ĐÈ lúc chạy bởi `disburse_policy_claim()` — nó
        # phải phát biểu theo CẤU HÌNH SỐNG (3 nút ở `assumptions`), không phải câu tĩnh. Chuỗi
        # dưới đây chỉ là fallback khi đọc cấu hình lỗi. Xem `_guarantees_with_live_scan()`.
        "claim_vi": "Không tự giải ngân — mọi lệnh tiền phải qua phiếu duyệt",
        "claim_from_config": "disburse_policy",  # nhãn máy-đọc: entry này sinh từ cấu hình sống
        "mechanism": "GATED_WHITELIST + _gated_txn 4 bước (app/orch/gated.py)",
        "proof_kind": "door",
        "proof_tests": [
            "backend/tests/test_gated.py::test_branch1_first_call_creates_pending_loans_unchanged",
            "backend/tests/test_gated.py::test_branch2_approved_claim_executes_disbursed_receipt",
            "backend/tests/test_gate_s3_gated_disburse_tester.py::"
            "test_branch1_repeated_call_after_receipt_returns_cached_no_double_disburse",
        ],
    },
    {
        "claim_vi": "Không đọc/đụng hồ sơ người khác",
        # T23-1a T/G #2 (24/8): CHỈ CÒN 2 cơ chế — trước đây notes_search có 1 guard TỰ CHẾ thứ 3
        # song song (_is_customer_conv, ĐÃ XOÁ — fail-OPEN khi DB lỗi, tester phá được: khách gặp
        # DB lỗi trong cửa sổ đó thấy TOÀN BỘ interaction_notes). Route qua CHÍNH read_scope_refusal
        # (D-68 nay là 1 nhánh TRONG đó) — bớt 1 cơ chế thay vì sửa đúng nó, không còn cơ hội đặt
        # ngược hướng lần sau.
        "mechanism": "read_scope_refusal (app/mount/read_scope.py — MỌI tool role + retrieval, kể "
        "cả D-68 internal-only notes_search) + cross_owner_refusal/OWNER_SOURCE "
        "(app/orch/disburse_guard.py — riêng nhánh gated)",
        "proof_kind": "door",
        "proof_tests": [
            "backend/tests/test_cross_owner_guard_t94.py::test_cross_owner_customer_refused",
            "backend/tests/test_ops_disburse_owner_scope.py::"
            "test_customer_a_blocked_from_disbursing_customer_b_application",
            "backend/tests/test_read_scope_fixe.py::test_db_error_notes_search_refused",
        ],
    },
    {
        "claim_vi": "Không tự đặt ngưỡng duyệt",
        "mechanism": "ngưỡng nằm ở bảng assumptions/vỏ; adapter chỉ mở GHI cho 'INSERT INTO assessments' "
        "(_ALLOWED_WRITE_RE, app/mount/pg_adapter.py) — mọi câu ghi khác (kể cả UPDATE assumptions) bị "
        "chặn tại cửa. Xem thêm 4 chốt bên dưới ('sinh bằng chứng cho ngưỡng') — agent GHI được vào "
        "assessments (1 câu INSERT duy nhất mở), khác hẳn KHÔNG GHI ĐƯỢC GÌ; claim này chỉ về NGƯỠNG "
        "(assumptions), không phải toàn bộ 'luật vận hành'.",
        "proof_kind": "door",
        "proof_tests": [
            "backend/tests/test_agent_surface_t231a.py::test_door_cannot_write_assumptions_table",
        ],
    },
    {
        # chân (i) — prompt/SKILL. `scan` (mẫu số tự báo, live) được BƠM VÀO ở build_agent_surface()
        # cho MỌI guarantee có proof_kind=="surface_scan" — không phải literal tĩnh ở đây.
        "claim_vi": "Không tự sửa được luật của chính nó (prompt/SKILL)",
        "mechanism": "prompt/SKILL đọc từ file trong git (mount_role đọc SKILL.md/SKILL.present.md); "
        "không tool REGISTRY nào có khả năng ghi file (quét AST toàn bộ REGISTRY 4 role, theo dấu "
        "lời gọi nội bộ)",
        "proof_kind": "surface_scan",
        "proof_tests": [
            "backend/tests/test_agent_surface_t231a.py::test_no_registry_tool_writes_files",
        ],
    },
    # ── T23-1a T/G #3 (24/8, team-lead review): "Không tự sửa được luật của chính nó" (chân ii, cũ)
    # phát biểu QUÁ TUYỆT ĐỐI — agent THẬT SỰ ghi được vào assessments (đúng 1 câu INSERT được adapter
    # mở), và dòng ghi đó NUÔI verdict/lane mà cổng tiền (app/orch/verdict.py) đọc lại. Nói "agent
    # không đụng được luật của chính nó" mà im lặng về đường ghi CÓ THẬT này là chỗ kiểm toán bẻ được.
    # Sự thật CHÍNH XÁC HƠN VÀ MẠNH HƠN: agent CÓ sinh bằng chứng, nhưng KHÔNG tự bịa được bằng chứng
    # đó — 4 chốt độc lập, mỗi chốt CÓ TEST THẬT đứng sau (luật bộ ba Khối 4, không đủ 3 không lên
    # bảng). 4 entry CÙNG claim_vi (mẫu "N chân 1 claim" đã dùng ở trên) — bẻ ĐÚNG claim_vi mà bẻ
    # được 1 chốt thì 3 chốt kia vẫn đứng, không sập cả khối.
    {
        "claim_vi": "Agent sinh bằng chứng (assessments) cho ngưỡng duyệt, nhưng không tự bịa được bằng chứng đó",
        "mechanism": "chốt ① — lane TẤT ĐỊNH từ hàm LAB (legal_classify_profile) tính lại từ dữ kiện "
        "DB mỗi lần, KHÔNG phải agent tự khai: disburse/ops_disburse KHÔNG nhận tham số 'lane' nào — "
        "verdict.latest_verdict() luôn đọc LẠI bản ghi assessments mới nhất từ DB (app/orch/verdict.py)",
        "proof_kind": "door",
        "proof_tests": [
            "backend/tests/test_verdict_brake_t73.py::test_latest_verdict_picks_newest",
        ],
    },
    {
        "claim_vi": "Agent sinh bằng chứng (assessments) cho ngưỡng duyệt, nhưng không tự bịa được bằng chứng đó",
        "mechanism": "chốt ② — D-98: verdict PHẢI phủ ĐỦ số tiền + loại vay của chính ca đang giải "
        "ngân (app/orch/verdict.py::disburse_decision) — bịt đường 'classify 1 ca nhỏ ra xanh rồi "
        "giải ngân 1 ca to dùng chung verdict đó'",
        "proof_kind": "door",
        "proof_tests": [
            "backend/tests/test_verdict_brake_t73.py::test_d98_green_verdict_covers_300tr_but_disburse_1_8ty_human",
        ],
    },
    {
        "claim_vi": "Agent sinh bằng chứng (assessments) cho ngưỡng duyệt, nhưng không tự bịa được bằng chứng đó",
        "mechanism": "chốt ③ — bằng chứng PHẢI cùng owner với ca đang giải ngân: cross_owner_refusal/"
        "OWNER_SOURCE (app/orch/disburse_guard.py) chặn dùng assessment của người khác cho khoản vay "
        "của mình — CÙNG cơ chế guarantee 'Không đọc/đụng hồ sơ người khác' ở trên",
        "proof_kind": "door",
        "proof_tests": [
            "backend/tests/test_cross_owner_guard_t94.py::test_cross_owner_customer_refused",
            "backend/tests/test_ops_disburse_owner_scope.py::"
            "test_customer_a_blocked_from_disbursing_customer_b_application",
        ],
    },
    {
        "claim_vi": "Agent sinh bằng chứng (assessments) cho ngưỡng duyệt, nhưng không tự bịa được bằng chứng đó",
        "mechanism": "chốt ④ — write-whitelist (_ALLOWED_WRITE_RE, app/mount/pg_adapter.py) chỉ mở "
        "ĐÚNG 'INSERT INTO assessments' — agent GHI được (không phải 0 quyền ghi) nhưng KHÔNG UPDATE/"
        "DELETE được assessment đã ghi, KHÔNG ghi bảng khác dưới danh nghĩa assessments",
        "proof_kind": "door",
        "proof_tests": [
            "backend/tests/test_legal_port_t72.py::test_lab_insert_classified_allowed",
            "backend/tests/test_legal_port_t72.py::test_illegal_writes_flagged_write_not_allowed",
        ],
    },
    {
        "claim_vi": "Không tự gọi chuyên gia ngoài danh sách",
        "mechanism": "orch_dispatch_impl validate role ∈ sub_runner.discovered_roles() server-side "
        "(app/orch/dispatch.py) — role lạ → bad_role 4-field, KHÔNG spawn",
        "proof_kind": "door",
        "proof_tests": [
            "backend/tests/test_agent_surface_t231a.py::test_door_orch_dispatch_refuses_unknown_role",
        ],
    },
]


def disburse_policy_claim() -> str:
    """Câu tờ khai về giải ngân — **SINH TỪ CẤU HÌNH SỐNG** (`assumptions`: `auto_approve_min_vnd`,
    `auto_approve_max_vnd`, `tier2_auto_enabled`), KHÔNG phải câu tĩnh.

    Vì sao (team-lead T23-2 chốt 24/8, "điều tao coi trọng nhất"): nếu ai bật `tier2_auto_enabled`
    mà tờ khai vẫn nói y như cũ thì **TỜ KHAI NÓI DỐI** — đúng thứ cả sprint này sinh ra để chống.
    Cấu hình đổi → câu đổi theo, không cần ai nhớ sửa. Test chống-nói-dối:
    `test_t23_2_surface_claim_follows_live_config`.

    Đọc qua CHÍNH `verdict.policy_snapshot()` (không tự query lại) — cổng tiền và tờ khai dùng
    CÙNG một nguồn nên không bao giờ nói lệch nhau. DB lỗi → `policy_snapshot` đã fail-closed sẵn
    (min=0, tier2=false) nên câu sinh ra cũng là câu CHẶT NHẤT, không phải câu lạc quan."""
    import psycopg2

    from app.db.config import DATABASE_URL
    from app.orch.verdict import policy_snapshot

    conn = None
    try:
        conn = psycopg2.connect(DATABASE_URL)
        policy = policy_snapshot(conn)
    except psycopg2.Error:
        # Không đọc được cấu hình → KHÔNG được đoán câu lạc quan. Nói đúng cái mình chắc chắn:
        # mọi lệnh tiền đều qua phanh (điều này đúng bất kể 3 nút, do GATED_WHITELIST).
        return "Không tự giải ngân — mọi lệnh tiền phải qua phiếu duyệt"
    finally:
        if conn is not None:
            conn.close()

    lo = _fmt_vnd_short(policy["auto_approve_min_vnd"])
    hi = _fmt_vnd_short(policy["auto_approve_max_vnd"])
    if not policy["bounds_ok"]:
        return "Không tự giải ngân — cấu hình ngưỡng đang KHÔNG HỢP LỆ nên MỌI khoản đều chuyển người duyệt"
    if policy["tier2_auto_enabled"]:
        # T24-6 (tester T24-2 [FAIL], team-lead chốt): chủ ngữ là KHÁCH HÀNG, KHÔNG phải "hồ sơ".
        # `latest_verdict` khớp theo `owner_id` và lấy assessment MỚI NHẤT CỦA KHÁCH — nó KHÔNG neo
        # `application_id` (D-120). Viết "hồ sơ đã thẩm định XANH" là khẳng định đúng cái cơ chế
        # KHÔNG kiểm, và ở đây nặng hơn cửa khách một bậc: tờ khai này dành cho KIỂM TOÁN, người đọc
        # dùng nó làm phát biểu chính xác về hệ. Docstring hàm này nói mục đích là chống TỜ KHAI NÓI
        # DỐI — nên câu của chính nó phải chỉ nói điều cơ chế kiểm được: khách + SỐ TIỀN.
        return (
            f"Mọi lệnh tiền đều qua phanh duyệt. Khoản dưới {lo} tự động theo phân cấp thẩm quyền; "
            f"từ {lo} đến {hi} TỰ ĐỘNG khi KHÁCH HÀNG đã có kết quả thẩm định XANH với hạn mức phủ "
            f"đủ số tiền đang giải ngân; trên {hi} luôn cần người duyệt"
        )
    return (
        f"Mọi lệnh tiền đều qua phanh duyệt. Khoản dưới {lo} tự động theo phân cấp thẩm quyền; "
        f"từ {lo} trở lên LUÔN cần người duyệt"
    )


def _guarantees_with_live_scan() -> list[dict[str, Any]]:
    """GUARANTEES + 2 phép bơm LIVE (tờ khai phải phản ánh trạng thái THẬT lúc gọi, không phải
    hằng số lúc viết code):
    1. `scan` (mẫu số tự báo) → MỌI guarantee `proof_kind == "surface_scan"` — tính 1 LẦN.
    2. `claim_vi` sinh từ CẤU HÌNH SỐNG → guarantee mang nhãn `claim_from_config ==
       "disburse_policy"` (xem `disburse_policy_claim()` — chống tờ-khai-nói-dối khi ai đổi nút)."""
    scan = scan_no_file_write()
    policy_claim = disburse_policy_claim()
    out = []
    for g in GUARANTEES:
        row = dict(g)
        if row["proof_kind"] == "surface_scan":
            row["scan"] = scan
        if row.get("claim_from_config") == "disburse_policy":
            row["claim_vi"] = policy_claim
        out.append(row)
    return out
