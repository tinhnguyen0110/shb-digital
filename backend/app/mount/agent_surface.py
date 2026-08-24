"""agent_surface.py — dẫn xuất "tờ khai quyền" (T23-1a), 100% TỪ CODE THẬT, 0 hằng viết tay ở
Khối 1-3. Nguồn: `roles/<role>/functions.py` (REGISTRY/SCHEMAS/ANNOTATIONS — CÙNG nguồn
`app.mount.mount_role` dùng để mount thật, không mở nguồn thứ hai — `role_introspect.py` đã tách
sẵn phần đọc chung) + `app.orch.gated` (GATED_WHITELIST/GATED_TOOLS) + `app.orch.orch_tools`/
`app.orch.common_tools` (tool VỎ). Router (`app/api/agent_surface.py`) CHỈ gọi `build_agent_surface()`
— không business logic ở router (layering §BE playbook).

── KHỐI 2 (chỉ-đọc hay có-khoá) ──
2 đường ĐỘC LẬP rồi ĐỐI CHIẾU: (i) khai báo `ANNOTATIONS[tool]["readOnlyHint"]` (None nếu LAB
không khai) · (ii) suy từ SQL — quét literal string/f-string là ARG của BẤT KỲ lời gọi nào trong
thân hàm (`_call_arg_sql_literals` — bắt cả `conn.execute("...")` trực tiếp LẪN mẫu THẬT chiếm đa
số trong roles/**: `_one(conn, "SELECT...", args)`/`_rows(conn, "SELECT...", args)`, helper
per-file bọc `.execute()` mà SQL literal nằm Ở ĐIỂM GỌI helper — lọc chỉ theo `.execute()` trực
tiếp bỏ sót gần hết bảng thật, đã xác nhận bằng dry-run T23-1a), phân loại write bằng CHÍNH regex
`app.mount.pg_adapter` dùng để CHẶN GHI (`_WRITE_HEAD_RE` — 1 nguồn duy nhất, không tự chế lần 2
→ không lệch định nghĩa "thế nào là câu ghi" giữa nơi CHẶN và nơi KHAI). Lệch
(declared_read_only=True nhưng write=True) → `mismatch:true`, KHÔNG tự chọn bên nào đúng.

── KHỐI 3 (chạm bảng nào) — CHỐNG "SỐ ĐẸP MÀ SAI" ──
`inspect.getsource(fn)` một mình KHÔNG đủ khi fn gọi hàm khác trong CÙNG codebase (ca thật:
`legal_classify_profile` tự chạy `legal_check_police`/`legal_verify_employment`/`legal_check_docs`/
`legal_check_compliance` (cùng file) + `credit_assess` (import từ `roles.credit.functions`) — trích
NGUYÊN 1 hàm sẽ ra 2 bảng (assessments, cic_records) trong khi bảng thật chạm rộng hơn NHIỀU. Xử:
BFS theo lời gọi hàm bị chặn `max_depth` bước, CHỈ đi vào target mà `__module__` thuộc `app.`/`roles.`
(hàm CỦA CHÍNH HỆ — loại builtin/stdlib/closure cục bộ tự nhiên vì `__module__` của chúng không
khớp tiền tố), có cycle-guard. `tables_source` khai TRUNG THỰC có follow hay không — KHÔNG bao giờ
ngụ ý "đã trích đủ" khi thực ra chỉ trích 1 hàm.
Tool GATED (`disburse`) có REGISTRY fn CHỈ LÀ STUB `raise` (T3-1 — SQL thật ở `GATED_TOOLS[name]`,
`app/orch/gated.py`) — nguồn xác định RÕ ĐỊA CHỈ (chính `GATED_WHITELIST` Khối 2 đã phải đọc), nên
Khối 3 CỘNG THÊM extract từ `GATED_TOOLS[name]` cho tool gated, đánh dấu `tables_source` khác đi.
Hàm nào (kể cả sau follow) vẫn ra 0 bảng → `"không trích được"`, CẤM mảng rỗng im lặng (chống-im-lặng
bắt buộc theo dispatch — mảng rỗng đọc thành "tool này không chạm bảng nào" là nói dối).

`tables_source` là chuỗi CHỈ ĐỂ HIỂN THỊ (value-space MỞ — "sql-static"/"+call-follow"/"+gated"/tổ
hợp) — KHÔNG bao giờ là đầu vào rẽ nhánh (architect T23-1a review 24/8 bắt được ca ráp lệch BE/FE
thật: FE code `!== 'sql-static' → ẩn bảng` theo hợp đồng liệt kê 2 giá trị, giấu mất đúng 2 tool
nhạy nhất — `ops_disburse` gated và `legal_classify_profile` 13-bảng-nhờ-call-follow). Field MÁY-
ĐỌC để rẽ nhánh: `tables_known: bool` (có trích được ≥1 bảng — True=TỐT) và
`tables_possibly_incomplete: bool` (có bảng NHƯNG `unresolved` — call-follow hết ngân sách/gặp
hàm-của-hệ đọc-source-lỗi — True=CẢNH BÁO). ⚠️ 2 field NGƯỢC POLARITY (architect chốt tên T23-1a
review 24/8: "GIỮ TÊN MÀY ĐÃ BUILD, đừng rename churn vô ích" — chấp nhận đánh đổi tên xấu hơn đổi
tên) — `tables_known=False` KHÔNG tự kéo `tables_possibly_incomplete=True` (2 bucket khác nhau:
"không trích được" vs "có bảng nhưng thiếu", không lẫn). Counters phái sinh: `tables_unresolved` =
đếm `not tables_known`; `tables_partial` = đếm `tables_known and tables_possibly_incomplete` (phải
đếm riêng, không được gộp/mất — mục "nên sửa luôn" architect nêu, đã làm).

Role lỗi import (`importlib.import_module` raise) → GHI DẤU vào `roles_failed_names` +
`counters.roles_failed`, router vẫn 200 với các role còn lại — KHÔNG được biến mất im lặng
("mảng rỗng làm mất 1 Ô, cả role biến mất làm mất 1 PHÒNG BAN — nói dối bằng vắng mặt", architect
T23-1a review 24/8, PHẢI SỬA #1).

`common_retrieval_tools` (top-level, SONG SONG `roles` — KHÔNG nhét vào `roles`, `_retrieval`
không phải role dispatch được): toolpack `roles/_retrieval/functions.py` mount vào COMMON server
(mọi role gọi được — wiki_lookup/wiki_search/wiki_related_docs/notes_search), hàng ĐẦY ĐỦ y hệt
tool role (Khối 2+3 chạy qua CHUNG `_tool_row`). Finding NẶNG NHẤT architect bắt được ở review
24/8: bản đầu chỉ liệt {name,server} cho nhóm này trong `vo_tools` — toolpack đọc dữ liệu THẬT
(`wiki_pages`, và với `notes_search` là `interaction_notes` — sổ tay RM ghi về khách, nhạy nhất
hệ) bị vô hình trên tờ khai. `notes_search` từng có khoá TẦNG MOUNT riêng (`_is_customer_conv`) —
guard đó FAIL-OPEN khi DB lỗi (tester phá được), đã XOÁ, route qua CHÍNH `read_scope_refusal`
(cùng choke point mọi tool khác) với 1 luật phụ D-68 (refuse mọi ca khách bất kể owner). Mỗi tool
row mang `access_guard` ("gated"|"read_scope" — suy từ `GATED_WHITELIST`, KHÔNG còn giá trị thứ
3) + `access_guard_detail` (None trừ tool có luật phụ như `notes_search`) — field team-lead/
architect yêu cầu thêm SAU vụ fail-open, để tờ khai tự phân biệt được "đi qua choke point" với
"có guard riêng" (chính lớp rủi ro vừa lộ). `vo_tools` giữ 6 tool CÒN LẠI (orch_dispatch/
orch_status/calc/present/present_form/purpose_resolve) ở dạng gọn — lý do CHÍNH XÁC ở
`vo_tools_note` (đọc TRƯỚC khi coi 6 tool đó là "sạch": `purpose_resolve` thật ra ĐỌC bảng
`restricted_purposes` qua đường KHÁC PGConnAdapter, Khối 2/3 CHƯA phủ được nó — giới hạn thật,
không phải khẳng định sạch).

── KHỐI 4 (guarantees) — xem GUARANTEES ở cuối file, mỗi dòng validate bằng
`tests/test_agent_surface_t231a.py::test_all_guarantee_proof_tests_exist_and_pass`. Guarantee
`proof_kind=="surface_scan"` PHẢI tự báo mẫu số đã soi (`scan.scanned_functions`/`scan.
scanned_roles`/`scan.unreadable`, bơm live ở `_guarantees_with_live_scan()`) — "một bằng chứng phủ
định không nói nó đã soi bao nhiêu thứ thì không phải bằng chứng, chỉ là 1 chữ sạch" (architect,
PHẢI SỬA #2); test guard tương ứng FAIL CỨNG nếu `scanned_functions==0` hoặc `unreadable>0`.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from app.mount import role_introspect  # noqa: F401 — re-export: import path cũ không gãy

# T25-3: câu chữ bản KHÁCH tách sang `customer_wording.py` (refactor thuần). Import lại NGUYÊN TÊN
# ở đây để mọi `from app.mount.agent_surface import ...` cũ (test/FE/router) KHÔNG gãy — ranh giới
# file đổi, hợp đồng import KHÔNG đổi. Phụ thuộc MỘT CHIỀU: file này → customer_wording.
from app.mount.customer_wording import (  # noqa: F401 — re-export giữ import path cũ
    _CLAIM_TOKEN_SOURCE,
    _CONFIG_DEPENDENT_CLAIM_LABEL,
    _TOKEN_RE,
    _VARIANT_BOUNDS_INVALID,
    _VARIANT_OFF,
    _VARIANT_ON,
    _VARIANT_PENDING_STATE,
    _VARIANT_UNKNOWN,
    _WORDING_PENDING_PREFIX,
    CUSTOMER_CLAIM_WORDING,
    _claim_tokens,
    _fmt_vnd_short,
    _live_policy,
    _render_claim,
    _tier2_variant,
)
from app.mount.customer_wording import (
    _config_dependent_claim_keys as _customer_config_dependent_claim_keys,
)
from app.mount.customer_wording import (
    build_customer_surface as _build_customer_surface_impl,
)

# T26-3: Khối 1-3 → `surface_introspect.py`, Khối 4 → `surface_guarantees.py` (refactor thuần).
# Re-export NGUYÊN TÊN ở đây để mọi `from app.mount.agent_surface import ...` cũ (test/FE/router)
# KHÔNG gãy — ranh giới file đổi, hợp đồng import KHÔNG đổi.
# ⚠️ Danh sách re-export phải suy từ thứ NGƯỜI TA THẬT SỰ IMPORT, không từ trí nhớ của người tách
# file: bản đầu T26-3 sót `_has_file_write_call` (một test của TESTER import nó) → suite đỏ dù
# "refactor thuần". Cách soát đúng: grep toàn repo mọi `from app.mount.agent_surface import ...`
# TRƯỚC khi tách, kể cả tên private — tên `_` vẫn là hợp đồng nếu đã có người dựa vào nó.
# ⚠️ D-148: shim giữ được đường IMPORT, KHÔNG giữ được điểm MONKEYPATCH. Ai vá bằng
# `monkeypatch.setattr(agent_surface, "<tên>", ...)` phải chuyển sang vá ĐÚNG module định nghĩa
# (`surface_introspect`/`surface_guarantees`), vì hàm được GỌI từ bên đó.
from app.mount.surface_guarantees import (  # noqa: F401 — re-export
    GUARANTEES,
    PROOF_KIND_LEGEND,
    _guarantees_with_live_scan,
    _has_file_write_call,
    _root_readable,
    _scan_targets,
    _vo_static_handlers,
    disburse_policy_claim,
    scan_no_file_write,
)
from app.mount.surface_introspect import (  # noqa: F401 — re-export
    _MAX_CALL_DEPTH,
    VO_TOOLS_NOTE,
    _retrieval_tools,
    _role_tools,
    _thin_vo_tools,
    _tool_row,
    collect_sql_literals,
    is_write_sql,
    tables_from_sql,
    walk_call_closure,
)

# (`_MAX_CALL_DEPTH`/`_TABLE_RE` đã theo Khối 1-3 sang `surface_introspect.py`;
#  `_MAX_CALL_DEPTH` vẫn re-export ở trên cho import cũ.)


# ── BẢN KHÁCH — wrapper giữ chữ ký CŨ (0 tham số). Thân hàm ở `customer_wording.py`; ở đây chỉ bơm
# `GUARANTEES` vào. Vì sao truyền tham số thay vì để bên kia import ngược: `customer_wording` mà
# import `agent_surface` là VÒNG — và vòng import chỉ nổ ở một số thứ tự import nhất định, tức lỗi
# xuất hiện tuỳ ca, đúng loại khó truy nhất.
def _config_dependent_claim_keys() -> set[str]:
    """{claim_vi TĨNH} của các guarantee phụ thuộc cấu hình — xem `customer_wording`."""
    return _customer_config_dependent_claim_keys(GUARANTEES)


def build_customer_surface() -> dict[str, Any]:
    """Bản khai quyền GỌN cho KHÁCH — xem `customer_wording.build_customer_surface`."""
    return _build_customer_surface_impl(GUARANTEES)


def build_agent_surface() -> dict[str, Any]:
    """Lắp Khối 1-4 thành shape CONTRACT (sprints/plan_sprint_23.md §HỢP ĐỒNG API). Router gọi
    hàm này TRẦN — không business logic ở router. Role lỗi import → KHÔNG sập cả tờ khai, NHƯNG
    KHÔNG được biến mất im lặng (architect T23-1a review 24/8: "mảng rỗng làm mất một Ô, cái này
    làm mất một ROLE — nói dối bằng vắng mặt") — ghi tên vào `roles_failed_names` + đếm
    `counters.roles_failed`, router vẫn trả 200 với 3 role còn lại thay vì giả vờ hệ có 4 role
    lành."""
    roles_out: list[dict[str, Any]] = []
    roles_failed_names: list[str] = []
    tools_total = 0
    tools_gated = 0
    tables_unresolved = 0
    tables_partial = 0
    mismatches = 0

    def _count(t: dict[str, Any]) -> None:
        nonlocal tools_total, tools_gated, tables_unresolved, tables_partial, mismatches
        tools_total += 1
        if t["gated"]:
            tools_gated += 1
        if not t["tables_known"]:
            tables_unresolved += 1
        if t["tables_known"] and t["tables_possibly_incomplete"]:
            tables_partial += 1
        if t["mismatch"]:
            mismatches += 1

    for role in role_introspect.known_role_dirs():
        try:
            tools = _role_tools(role)
        except Exception:  # noqa: BLE001 — role lỗi import: GHI DẤU (roles_failed), KHÔNG sập cả tờ khai
            roles_failed_names.append(role)
            continue
        for t in tools:
            _count(t)
        roles_out.append({"role": role, "tools": tools})

    common_retrieval_tools = _retrieval_tools()
    for t in common_retrieval_tools:
        _count(t)

    return {
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "roles": roles_out,
        "roles_failed_names": roles_failed_names,
        "common_retrieval_tools": common_retrieval_tools,
        "vo_tools": _thin_vo_tools(),
        "vo_tools_note": VO_TOOLS_NOTE,
        "guarantees": _guarantees_with_live_scan(),
        "proof_kind_legend": PROOF_KIND_LEGEND,
        "counters": {
            "tools_total": tools_total,
            "tools_gated": tools_gated,
            "tables_unresolved": tables_unresolved,
            "tables_partial": tables_partial,
            "mismatches": mismatches,
            "roles_failed": len(roles_failed_names),
        },
    }
