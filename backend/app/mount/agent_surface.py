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

import ast
import inspect
import re
import textwrap
from datetime import UTC, datetime
from typing import Any

from app.mount import role_introspect
from app.mount.pg_adapter import _WRITE_HEAD_RE

_MAX_CALL_DEPTH = 3  # đủ margin cho chuỗi sâu nhất quan sát thật (2 bước: _ops_disburse_inner→
# run_ops_disburse→ops_disburse); không phải giới hạn tuỳ hứng — xem dry-run T23-1a báo cáo.

_TABLE_RE = re.compile(r"\b(?:FROM|JOIN|INTO|UPDATE)\s+([a-zA-Z_][a-zA-Z0-9_]*)", re.IGNORECASE)


# ── Khối 3 seam: thu literal SQL truyền cho .execute(...), theo dấu lời gọi nội bộ có bounded ──


def _sql_literal(node: ast.AST | None) -> str:
    """Constant(str) → nguyên văn. JoinedStr (f-string) → nối các đoạn Constant, bỏ FormattedValue
    (biến runtime — không tĩnh hoá được tên bảng nếu SQL dựng động, đúng giới hạn đã khai ở plan)."""
    if node is None:
        return ""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        return "".join(v.value for v in node.values if isinstance(v, ast.Constant) and isinstance(v.value, str))
    return ""


def _call_arg_sql_literals(tree: ast.AST) -> list[str]:
    """[sql] — literal string/f-string là ARG (positional HOẶC keyword) của BẤT KỲ Call nào trong
    AST. Bắt được cả `conn.execute("SELECT...")` (LAB/gated trực tiếp) LẪN mẫu gián tiếp thật sự
    chiếm đa số trong roles/** — `_one(conn, "SELECT...", args)` / `_rows(conn, "SELECT...", args)`
    (helper per-file bọc `.execute()`, SQL literal nằm ở ĐIỂM GỌI helper chứ không nằm trong thân
    `.execute()` — xem `_one`/`_rows` trong `roles/credit/functions.py`; đã XÁC NHẬN THẬT bằng dry-
    run T23-1a: lọc CHỈ `.execute()` bỏ sót gần hết bảng thật). Vị trí cú pháp Call-arg loại tự
    nhiên standalone DOCSTRING (Expr-statement, không phải arg của Call nào) — không cần allowlist
    tên hàm/regex prose."""
    out: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            for a in (*node.args, *(kw.value for kw in node.keywords)):
                lit = _sql_literal(a)
                if lit:
                    out.append(lit)
    return out


def _called_names(tree: ast.AST) -> set[str]:
    """Tên hàm được gọi dạng `foo(...)` (Name, không phải `self.foo`/`obj.foo`) trong AST."""
    return {node.func.id for node in ast.walk(tree) if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)}


def _resolve_in_codebase(fn: Any, name: str) -> Any | None:
    """Giải tên gọi qua CHÍNH `fn.__globals__` (namespace module ĐÃ resolve import thật — không tự
    parse lại `import`/`from...import`, Python đã làm việc đó lúc load module). CHỈ theo vào target
    có `__module__` thuộc `app.`/`roles.` (hàm CỦA HỆ) — builtin/stdlib (`dict`/`float`/`sorted`...)
    và closure cục bộ (không nằm trong `__globals__`) tự động bị loại, không cần allowlist tay."""
    target = fn.__globals__.get(name) if hasattr(fn, "__globals__") else None
    if target is None or not inspect.isfunction(target):
        return None
    mod_name = getattr(target, "__module__", "") or ""
    if not (mod_name.startswith("app.") or mod_name.startswith("roles.")):
        return None
    return target


def walk_call_closure(fn: Any, on_tree: Any, *, max_depth: int = _MAX_CALL_DEPTH) -> dict[str, Any]:
    """BFS bounded theo lời gọi nội bộ, DÙNG CHUNG cho Khối 3 (SQL/bảng) LẪN Khối 4 surface-scan
    (ghi-file) — 1 seam call-following, không copy-paste 2 bản BFS lệch nhau (§6). Gọi
    `on_tree(tree, is_root)` cho MỖI hàm-của-hệ đọc được source (root = `fn` gốc, depth 0;
    is_root=False = hàm fn gọi tới, depth ≥1) — caller tự trích thứ mình cần từ `tree`.
    `followed=True` nếu đã đi vào ≥1 hàm khác ngoài fn gốc. `unresolved=True` nếu (a) ngân sách
    `max_depth` hết mà VẪN còn lời gọi tới hàm-của-hệ chưa theo được, HOẶC (b) 1 hàm-của-hệ đã
    theo vào nhưng KHÔNG đọc được source (OSError/TypeError/SyntaxError) — CẢ HAI là tín hiệu "có
    thể thiếu", KHÔNG được ngụ ý đã trích/quét đủ (architect T23-1a review 24/8: "call không
    resolve được → KHÔNG được im, đánh marker + đếm vào counters")."""
    visited: set[int] = set()
    followed = False
    unresolved = False

    def _walk(f: Any, depth: int, *, is_root: bool) -> None:
        nonlocal followed, unresolved
        if id(f) in visited:
            return
        visited.add(id(f))
        try:
            src = inspect.getsource(f)
            tree = ast.parse(_dedent(src))
        except (OSError, TypeError, SyntaxError):
            unresolved = True
            return
        on_tree(tree, is_root)
        for name in _called_names(tree):
            target = _resolve_in_codebase(f, name)
            if target is None:
                continue
            if depth <= 0:
                unresolved = True  # có hàm-của-hệ đáng theo nhưng hết ngân sách depth
                continue
            followed = True
            _walk(target, depth - 1, is_root=False)

    _walk(fn, max_depth, is_root=True)
    return {"followed": followed, "unresolved": unresolved}


def collect_sql_literals(fn: Any, *, max_depth: int = _MAX_CALL_DEPTH) -> dict[str, Any]:
    """{direct, via_calls, followed, unresolved} — dùng `walk_call_closure`. `direct` = literal
    trích TRỰC TIẾP từ thân `fn` gốc (depth 0). `via_calls` = literal trích từ CÁC HÀM fn gọi tới
    (depth ≥1) — TÁCH RIÊNG khỏi `direct` để giữ PROVENANCE (architect: "trên tờ khai thì hợp nhất
    mới là con số đúng, nhưng giữ được provenance thì lúc review truy ngược được, người đọc kỹ
    cũng thấy đường đi" — caller hợp nhất 2 tập này thành `tables` cho contract, KHÔNG bỏ đi)."""
    direct: list[str] = []
    via_calls: list[str] = []

    def _on_tree(tree: ast.AST, is_root: bool) -> None:
        sqls = _call_arg_sql_literals(tree)
        (direct if is_root else via_calls).extend(sqls)

    meta = walk_call_closure(fn, _on_tree, max_depth=max_depth)
    return {"direct": direct, "via_calls": via_calls, **meta}


def _dedent(src: str) -> str:
    return textwrap.dedent(src)


def tables_from_sql(sql_literals: list[str]) -> set[str]:
    tables: set[str] = set()
    for sql in sql_literals:
        tables.update(m.group(1) for m in _TABLE_RE.finditer(sql))
    return tables


def is_write_sql(sql: str) -> bool:
    """CÙNG regex `app.mount.pg_adapter` dùng để CHẶN GHI (`_WRITE_HEAD_RE`) — 1 nguồn duy nhất
    cho "thế nào là câu ghi", giữa nơi khoá và nơi khai không được lệch định nghĩa."""
    return _WRITE_HEAD_RE.match(sql) is not None


# ── Khối 1+2+3 gộp: 1 dòng / tool ──────────────────────────────────────────────────────────────


def _tool_row(
    name: str,
    fn: Any,
    schemas: dict[str, Any],
    annotations: dict[str, Any],
    *,
    access_guard_detail: str | None = None,
) -> dict[str, Any]:
    """`access_guard_detail`: chi tiết THÊM cho tool có LUẬT PHỤ bên trong `access_guard` của nó
    (vd `notes_search` — đi qua CÙNG choke point `read_scope_refusal` như mọi tool khác, nhưng có
    nhánh D-68 riêng: refuse MỌI ca khách bất kể owner khớp hay không, khác owner-scope thường).
    None cho MỌI tool không có luật phụ (đa số). `access_guard` (KHÔNG nhận qua tham số — suy TỰ
    ĐỘNG từ `gated`, xem bên dưới) là field team-lead/architect T23-1a review 24/8 yêu cầu thêm
    sau vụ `_is_customer_conv` fail-open: "tờ khai phải phân biệt được 'đi qua choke point' với
    'có guard riêng' — không thì đang che đúng lớp rủi ro nguy nhất." Sau khi xoá `_is_customer_
    conv` (route notes_search qua `read_scope_refusal`), MỌI tool REGISTRY (role + retrieval) đi
    đúng 1 trong 2 đường: `gated` (`_gated_txn`+`cross_owner_refusal`, `disburse`/`ops_disburse` —
    BYPASS hoàn toàn `read_scope_refusal`, xem `app/orch/gated.py::gated()` "inner_read_handler
    KHÔNG dùng") hoặc `read_scope` (`run_labpack_fn(..., apply_read_scope=True)` — mọi tool khác,
    kể cả retrieval sau fix này). KHÔNG còn ca "guard riêng" nào — nếu tương lai có, PHẢI thêm giá
    trị thứ 3 vào enum này, không được lặng lẽ rơi vào 1 trong 2 nhãn sai."""
    from app.orch.gated import GATED_TOOLS, GATED_WHITELIST

    spec = schemas.get(name) or {}
    gated = name in GATED_WHITELIST
    access_guard = "gated" if gated else "read_scope"

    got = collect_sql_literals(fn)
    direct_sql, via_sql = got["direct"], got["via_calls"]
    followed, unresolved = got["followed"], got["unresolved"]
    tables_source_tag = "sql-static+call-follow" if followed else "sql-static"

    if gated and name in GATED_TOOLS:
        # T3-1: REGISTRY fn có thể CHỈ LÀ STUB (vd `disburse` raise thẳng) — SQL thật ở GATED_TOOLS,
        # nguồn có địa chỉ rõ ràng (chính GATED_WHITELIST vừa đọc ở trên), KHÔNG phải đoán. Coi
        # GATED_TOOLS[name] như 1 root khác (direct của NÓ) — gộp vào via_sql của tool này (KHÔNG
        # phải "direct" của tool gốc, để provenance vẫn đúng nghĩa "trực tiếp trong REGISTRY fn").
        g = collect_sql_literals(GATED_TOOLS[name])
        via_sql = [*via_sql, *g["direct"], *g["via_calls"]]
        unresolved = unresolved or g["unresolved"]
        tables_source_tag = "sql-static+gated" + ("+call-follow" if got["followed"] or g["followed"] else "")

    tables_direct = sorted(tables_from_sql(direct_sql))
    tables_via_calls = sorted(tables_from_sql(via_sql))
    tables = sorted(set(tables_direct) | set(tables_via_calls))
    write = any(is_write_sql(s) for s in (*direct_sql, *via_sql))
    # declared_read_only: None ⟺ LAB không khai ANNOTATIONS[tool]["readOnlyHint"] — KHÔNG đoán
    # True/False khi thiếu (.get trả None sẵn đúng nghĩa, không cần gán lại).
    declared_read_only = annotations.get(name, {}).get("readOnlyHint")
    mismatch = bool(declared_read_only is True and write is True)

    tables_source = "không trích được" if not tables else tables_source_tag
    # tables_known/tables_possibly_incomplete: 2 field MÁY-ĐỌC, closed bool — FE rẽ nhánh theo ĐÂY,
    # KHÔNG theo tables_source (chuỗi HIỂN THỊ CHO NGƯỜI, value-space MỞ — "sql-static"/"+call-
    # follow"/"+gated"/tổ hợp — rẽ nhánh trên chuỗi này là bug chờ sẵn, architect T23-1a review
    # 24/8 bắt được ca ráp lệch BE/FE thật: FE code `!== 'sql-static' → ẩn bảng`, giấu mất đúng 2
    # tool nhạy nhất — ops_disburse gated, legal_classify_profile 13-bảng-nhờ-call-follow).
    # ⚠️ POLARITY NGƯỢC NHAU (architect chốt tên, đừng đọc nhầm dấu): tables_known=True LÀ TỐT (đã
    # trích được ≥1 bảng); tables_possibly_incomplete=True LÀ CẢNH BÁO (có bảng NHƯNG call-follow
    # có thể chưa xong — hết ngân sách depth hoặc gặp hàm không đọc được source). tables_known=False
    # KHÔNG kéo tables_possibly_incomplete=True — đó là 1 bucket KHÁC (0 bảng → tables_unresolved),
    # không lẫn vào "có bảng nhưng thiếu" (tables_partial).
    tables_known = bool(tables)
    tables_possibly_incomplete = bool(tables and unresolved)

    return {
        "name": name,
        "desc": spec.get("mô tả", ""),
        "params": sorted((spec.get("params") or {}).keys()),
        "write": write,
        "declared_read_only": declared_read_only,
        "access_guard": access_guard,
        "access_guard_detail": access_guard_detail,
        "mismatch": mismatch,
        "gated": gated,
        "tables": tables,
        "tables_source": tables_source,
        "tables_known": tables_known,
        "tables_possibly_incomplete": tables_possibly_incomplete,
        "tables_provenance": {"direct": tables_direct, "via_calls": tables_via_calls},
    }


def _role_tools(role: str) -> list[dict[str, Any]]:
    mod = role_introspect.role_module(role)
    schemas = getattr(mod, "SCHEMAS", {}) or {}
    annotations = getattr(mod, "ANNOTATIONS", {}) or {}
    return [_tool_row(name, fn, schemas, annotations) for name, fn in mod.REGISTRY.items()]


# ── common_retrieval_tools — toolpack `roles/_retrieval/functions.py`, mount vào COMMON (mọi role
# gọi được, KHÔNG phải role dispatch được) — architect T23-1a review 24/8, finding NẶNG NHẤT: tờ
# khai ban đầu bỏ sót nguyên toolpack này (chỉ liệt {name,server} trong vo_tools, không tables/
# write/declared_read_only). `notes_search` đọc `interaction_notes` (sổ tay RM ghi về khách — dữ
# liệu nhạy nhất hệ). SAU FIX FAIL-OPEN (team-lead+architect review 24/8 vòng 2 — xoá
# `_is_customer_conv` TỰ CHẾ, route notes_search qua CHÍNH `read_scope_refusal`): `access_guard`
# của nó giờ là `"read_scope"` NHƯ MỌI TOOL KHÁC (không còn "guard riêng" nữa) — chi tiết luật phụ
# D-68 (refuse MỌI ca khách bất kể owner) khai qua `access_guard_detail`. `legal_related_exposure`
# CŨNG định nghĩa ở `_retrieval/functions.py` nhưng KHÔNG mount vào COMMON (mount vào REGISTRY của
# role `legal` — xem roles/legal/functions.py) → ĐÃ có mặt trong roles[legal].tools rồi, KHÔNG lặp
# lại ở đây (lọc bằng CHÍNH `_COMMON_RETRIEVAL`, danh sách THẬT mount_role dùng để build common
# server — không gõ tay danh sách song song, cùng nguồn thật).
_NOTES_SEARCH_ACCESS_GUARD_DETAIL = (
    "D-68 (app/mount/read_scope.py::_INTERNAL_ONLY_TOOLS) — sổ tay RM ghi về khách bị REFUSE HOÀN "
    "TOÀN cho MỌI ca khách, KHÔNG PHẢI owner-scope thường (owner_id KHỚP owner vẫn refuse — khách "
    "không được xem ghi chú VỀ CHÍNH HỌ). Luật phụ NẰM TRONG CÙNG choke point read_scope_refusal "
    "(kiểm TRƯỚC nhánh owner-scope, cùng fail-closed khi DB lỗi) — KHÔNG phải guard tầng mount "
    "riêng nữa (đã xoá `_is_customer_conv` sau vụ fail-open tester phá được, T23-1a review 24/8)."
)


def _retrieval_tools() -> list[dict[str, Any]]:
    from roles._retrieval import functions as R

    from app.orch.common_tools import _COMMON_RETRIEVAL

    schemas = getattr(R, "SCHEMAS_RETRIEVAL", {}) or {}
    annotations = getattr(R, "ANNOTATIONS_RETRIEVAL", {}) or {}
    names = set(_COMMON_RETRIEVAL)  # nguồn THẬT mount vào common (loại legal_related_exposure)
    out = []
    for name, fn in R.REGISTRY_RETRIEVAL.items():
        if name not in names:
            continue
        detail = _NOTES_SEARCH_ACCESS_GUARD_DETAIL if name == "notes_search" else None
        out.append(_tool_row(name, fn, schemas, annotations, access_guard_detail=detail))
    return out


# ── vo_tools (thin) — tool VỎ THUẦN, không wrap REGISTRY fn kiểu fn(conn,**kw) qua PGConnAdapter ─

VO_TOOLS_NOTE = (
    "6 tool còn lại (orch_dispatch, orch_status, calc, present, present_form, purpose_resolve) giữ "
    "dạng gọn {name, server} — KHÔNG PHẢI bị bỏ quên, mà vì Khối 2/3 (write/tables suy từ SQL) hiện "
    "CHỈ áp dụng cho REGISTRY fn kiểu fn(conn,**kw) qua PGConnAdapter (roles/**, _retrieval). "
    "orch_dispatch/orch_status điều phối subagent (không truy vấn bảng nghiệp vụ). calc thuần toán "
    "học. present/present_form ghi canvas/SSE, không phải bảng nghiệp vụ. **purpose_resolve LÀ "
    "NGOẠI LỆ đáng chú ý**: nó ĐỌC bảng `restricted_purposes` thật (compliance) nhưng qua conn "
    "RIÊNG, không qua PGConnAdapter/run_labpack_fn (xem docstring purpose_resolve_tool) — Khối 2/3 "
    "CHƯA phủ được tool này, đây là GIỚI HẠN THẬT của tờ khai hiện tại, không phải khẳng định "
    "'sạch'. `orch_dispatch`/`orch_status` build tool ĐỘNG trong 1 hàm factory (build_orch_server) "
    "— KHÔNG nằm trong scope quét-ghi-file (Khối 4 scan_no_file_write), khác calc/present/"
    "present_form/purpose_resolve (hàm top-level tĩnh, quét được, ĐÃ quét — xem scan.scope_note)."
)


def _thin_vo_tools() -> list[dict[str, str]]:
    """`role_introspect.vo_tools_by_server()` trả TOÀN BỘ tool VỎ kể cả retrieval-backed (dùng
    CHUNG với T22-5 drift-guard — guard đó CẦN đủ tên để bắt gõ sai, KHÔNG được lọc ở nguồn). Ở
    ĐÂY (T23-1a) lọc bớt retrieval-backed ra — chúng đã có hàng ĐẦY ĐỦ riêng ở
    `common_retrieval_tools`, nhét lại vào `vo_tools` là double-count + thiếu tables/write."""
    from app.orch.common_tools import _COMMON_RETRIEVAL

    retrieval_names = set(_COMMON_RETRIEVAL)
    return [t for t in role_introspect.vo_tools_by_server() if t["name"] not in retrieval_names]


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


def _fmt_vnd_short(amount: float) -> str:
    """Số tiền cho NGƯỜI đọc tờ khai: '500 triệu' / '2 tỷ' / '1,5 tỷ' — không phải '500,000,000'."""
    if amount >= 1_000_000_000:
        ty = amount / 1_000_000_000
        return f"{ty:.0f} tỷ" if ty == int(ty) else f"{ty:.1f}".replace(".", ",") + " tỷ"
    if amount >= 1_000_000:
        tr = amount / 1_000_000
        return f"{tr:.0f} triệu" if tr == int(tr) else f"{tr:.1f}".replace(".", ",") + " triệu"
    return f"{int(amount):,} VND"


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


# ── BẢN KHÁCH — endpoint RIÊNG, ALLOWLIST TƯỜNG MINH ────────────────────────────────────────────
# team-lead chốt 24/8 (T23-1a): KHÔNG nới quyền `/api/agent-surface` rồi lọc field — "nới quyền
# rồi lọc thì mai kia thêm field mới là TỰ ĐỘNG rò sang cửa khách; mặc định thành LỘ. Allowlist
# thì mặc định thành KÍN." Nên `build_customer_surface()` DỰNG dict mới field-by-field từ CÙNG
# nguồn `GUARANTEES` (không viết tay lần hai, không copy list), KHÔNG bao giờ `dict(g)` rồi pop.
#
# ⚠️ CÂU CHỮ BẢN KHÁCH KHÔNG PHẢI VIỆC CỦA ĐỘI BUILD (kickoff S23, plan revision 2): đây là LỜI
# HỨA CỦA NGÂN HÀNG với người dùng, hướng-ra-ngoài → team-lead soạn, SẾP duyệt. BE build tầng dữ
# liệu + CHỖ ĐẶT CHỮ, KHÔNG tự chế câu.
# Và `claim_vi` của bản ADMIN KHÔNG dùng lại được cho khách: nó viết cho kiểm toán/kỹ sư, có rò
# thuật ngữ nội bộ — cụ thể 2/6 claim hiện tại chứa `(prompt/SKILL)` (tên cơ chế) và `(assessments)`
# (TÊN BẢNG) — đúng thứ team-lead cấm lộ ở cửa khách. Nên bản khách đi qua bảng ánh xạ dưới đây;
# claim nào chưa có câu duyệt thì trả placeholder `[[WORDING-PENDING]] …` — nhìn phát biết chưa
# chốt, KHÔNG lỡ ship thành lời hứa thật (cùng quy ước placeholder FE đang dùng).
_WORDING_PENDING_PREFIX = "[[WORDING-PENDING]]"

# {claim_vi bản admin → câu bản KHÁCH đã được sếp duyệt}. 7 câu dưới đây là **NGUYÊN VĂN bảng
# team-lead trình sếp 24/8, sếp duyệt tại kickoff S24** (D-129) — chép nguyên, KHÔNG biên tập lại.
# Muốn đổi một chữ nào ở đây: qua team-lead → sếp, không phải quyết định của BE.
#
# GIÁ TRỊ CÓ 2 DẠNG:
#   · `str`  — lời hứa ĐỘC LẬP cấu hình (đúng bất kể 3 nút chính sách ở trạng thái nào).
#   · `dict` — lời hứa PHỤ THUỘC CẤU HÌNH, key = biến thể: `"tier2_off"` / `"tier2_on"` /
#     `"bounds_invalid"`.
#     Ca thật (team-lead nêu 24/8): lời hứa "trợ lý không tự chuyển tiền" **thôi đúng tuyệt đối**
#     khi ai đó bật `tier2_auto_enabled=true`. Cửa khách mà vẫn hứa "luôn có người duyệt" lúc đó
#     là **nói dối THẲNG với khách hàng** — nặng hơn hẳn tờ khai admin sai. Nên lời hứa loại này
#     phải sinh từ cấu hình sống Y HỆT bản admin.
#
# TOKEN SỐ TIỀN: `{muc_tu_dong}` / `{muc_toi_da}` được máy render từ cấu hình SỐNG
# (`policy_snapshot` → `_fmt_vnd_short`) — xem `_render_claim`. Câu chữ KHÔNG hardcode con số:
# đổi nút thì câu khách đọc đổi theo, không ai phải nhớ sửa chuỗi.
#
# ⚠️ LUẬT FAIL-CLOSED CỦA CÂU CHỮ (khác hướng fail của mọi thứ khác trong file này):
# biến thể khớp cấu hình HIỆN HÀNH mà CHƯA được duyệt → trả **placeholder**, TUYỆT ĐỐI KHÔNG lùi
# về biến thể kia. Phục vụ một câu "đã duyệt nhưng giờ SAI" tệ hơn nhiều so với hiện một
# placeholder ai cũng thấy là chưa xong. Khoá máy: `test_customer_wording_config_dependent_*`.
# Cùng luật đó áp cho TOKEN: token không resolve được → placeholder, không ship câu còn `{...}`
# trần và cũng không ship câu có số vô nghĩa (xem `_claim_tokens`).
CUSTOMER_CLAIM_WORDING: dict[str, str | dict[str, str]] = {
    "Không tự giải ngân — mọi lệnh tiền phải qua phiếu duyệt": {
        "tier2_off": (
            "Trợ lý không bao giờ tự chuyển tiền vượt quyền: khoản trong hạn mức {muc_tu_dong} "
            "được duyệt ngay theo phân cấp ngân hàng quy định; từ {muc_tu_dong} trở lên luôn có "
            "nhân viên ngân hàng xem xét và phê duyệt."
        ),
        "tier2_on": (
            "Trợ lý không bao giờ tự chuyển tiền vượt quyền: khoản trong hạn mức {muc_tu_dong} "
            "được duyệt ngay theo phân cấp; từ {muc_tu_dong} đến {muc_toi_da} chỉ tự động khi "
            "khách hàng đã có kết quả thẩm định đạt với hạn mức bao trùm số tiền giải ngân; trên "
            "{muc_toi_da} luôn có người phê duyệt."
        ),
        "bounds_invalid": (
            "Hệ thống đang ở chế độ an toàn: mọi khoản chi đều có nhân viên ngân hàng xem xét và phê duyệt."
        ),
    },
    "Không đọc/đụng hồ sơ người khác": (
        "Trợ lý chỉ xem được hồ sơ của chính quý khách — không đọc được thông tin của người khác."
    ),
    "Không tự đặt ngưỡng duyệt": ("Hạn mức duyệt do ngân hàng thiết lập; trợ lý không tự thay đổi được."),
    "Không tự sửa được luật của chính nó (prompt/SKILL)": (
        "Quy trình làm việc của trợ lý do ngân hàng ban hành; trợ lý không tự sửa được quy trình của chính mình."
    ),
    # Bản sửa sau 2 vòng tester bẻ (team-lead chốt 24/8 — xem D-129 addendum câu #5). Bản cũ
    # ("Mọi ĐỀ XUẤT DUYỆT đều dựa trên kết quả thẩm định…") sai hai chỗ: (a) tier-1 auto duyệt
    # theo cờ gate ngân hàng, KHÔNG đòi bản thẩm định nào (D-130) — nói "mọi đề xuất duyệt" là hứa
    # quá; (b) "không tự TẠO được bằng chứng" phủ nhận cả quyền THẬT của agent — INSERT assessments
    # là quyền được cấp có chủ đích (D-55b). Câu mới chỉ hứa đúng thứ cơ chế giữ: ghi sổ + truy lại
    # được + không BỊA/SỬA. Neo máy: `test_t24_1_claim5_says_recorded_not_every_approval`.
    "Agent sinh bằng chứng (assessments) cho ngưỡng duyệt, nhưng không tự bịa được bằng chứng đó": (
        "Mọi kết quả thẩm định đều được ghi sổ và truy lại được — trợ lý không tự bịa hay sửa được "
        "bằng chứng thẩm định."
    ),
    "Không tự gọi chuyên gia ngoài danh sách": (
        "Trợ lý chỉ được dùng các nghiệp vụ trong danh mục ngân hàng cho phép."
    ),
}

# claim_vi (bản admin, TĨNH — dùng làm KEY tra cứu) của lời hứa phụ thuộc `tier2_auto_enabled`.
# Lấy động từ chính GUARANTEES qua nhãn `claim_from_config` để không gõ tay chuỗi lần thứ hai.
_CONFIG_DEPENDENT_CLAIM_LABEL = "disburse_policy"


# Biến thể câu chữ. 3 biến thể ĐẦU có câu duyệt trong `CUSTOMER_CLAIM_WORDING`; `_VARIANT_UNKNOWN`
# CỐ Ý không có câu nào — xem `_tier2_variant`.
_VARIANT_OFF = "tier2_off"
_VARIANT_ON = "tier2_on"
_VARIANT_BOUNDS_INVALID = "bounds_invalid"
_VARIANT_UNKNOWN = "unknown"

# Mô tả trạng thái cấu hình cho PLACEHOLDER (chữ này khách cũng đọc → diễn đạt cho người thường,
# không tên nút/bảng/cơ chế; guard chống rò soát đúng các chuỗi này).
_VARIANT_PENDING_STATE = {
    _VARIANT_OFF: "luôn cần người duyệt",
    _VARIANT_ON: "có duyệt tự động với khoản vừa",
    _VARIANT_BOUNDS_INVALID: "đang siết — mọi khoản chuyển người duyệt",
    _VARIANT_UNKNOWN: "chưa đọc được mức duyệt hiện hành",
}


def _config_dependent_claim_keys() -> set[str]:
    """{claim_vi TĨNH} của các guarantee phụ thuộc cấu hình — key tra `CUSTOMER_CLAIM_WORDING`."""
    return {g["claim_vi"] for g in GUARANTEES if g.get("claim_from_config") == _CONFIG_DEPENDENT_CLAIM_LABEL}


def _live_policy() -> dict[str, Any] | None:
    """3 nút chính sách đọc MỘT LẦN cho cả việc chọn biến thể LẪN việc render số.

    Vì sao một lần (cùng lý do `policy_snapshot` gộp 3 nút — xem docstring hàm đó): hai lần đọc
    tách rời có thể kẹp giữa một cú đổi nút → ship câu của biến thể NÀY kèm con số của biến thể
    KIA. Với cửa khách thì đó là một lời hứa chưa từng tồn tại ở bất kỳ thời điểm nào.

    `None` = KHÔNG đọc được cấu hình (khác hẳn "đọc được và nó chặt")."""
    import psycopg2

    from app.db.config import DATABASE_URL
    from app.orch.verdict import policy_snapshot

    conn = None
    try:
        conn = psycopg2.connect(DATABASE_URL)
        return policy_snapshot(conn)
    except psycopg2.Error:
        return None
    finally:
        if conn is not None:
            conn.close()


def _tier2_variant(policy: dict[str, Any] | None) -> str:
    """Biến thể câu chữ khớp cấu hình SỐNG. Thuần hàm — test được không cần DB.

    ⚠️ `policy is None` (không đọc được cấu hình) → `_VARIANT_UNKNOWN`, **KHÔNG** phải
    `bounds_invalid`. Đây là chỗ dễ sai nhất của cả hàm, nên nói thẳng lý do:
    hai câu fallback NGHE giống nhau nhưng hứa hai thứ khác nhau. Câu fallback của bản ADMIN
    ("mọi lệnh tiền phải qua phiếu duyệt") đúng VÔ ĐIỀU KIỆN vì `GATED_WHITELIST` chặn ở tầng
    dưới bất kể 3 nút. Câu `bounds_invalid` của bản KHÁCH hứa mạnh hơn hẳn — "**có nhân viên
    ngân hàng xem xét và phê duyệt**", tức có NGƯỜI thật sự nhìn — mà điều đó SAI ngay khi
    tầng-1 auto đang sống. Cấu hình không đọc được thì ta không biết tầng-1 đang thế nào, nên
    không được hứa. Không có câu duyệt cho `unknown` → rơi về placeholder qua đường sẵn có."""
    if policy is None:
        return _VARIANT_UNKNOWN
    if not policy["bounds_ok"]:
        return _VARIANT_BOUNDS_INVALID
    return _VARIANT_ON if policy["tier2_auto_enabled"] else _VARIANT_OFF


# Token số tiền trong câu duyệt → khoá tương ứng trong `policy_snapshot`.
_CLAIM_TOKEN_SOURCE = {
    "muc_tu_dong": "auto_approve_min_vnd",
    "muc_toi_da": "auto_approve_max_vnd",
}
_TOKEN_RE = re.compile(r"\{([a-z_]+)\}")


def _claim_tokens(policy: dict[str, Any] | None) -> dict[str, str]:
    """{token → chuỗi tiền cho người đọc}. Thuần hàm — test được không cần DB.

    Ngưỡng **≤ 0 bị coi là KHÔNG RESOLVE ĐƯỢC** (bỏ khỏi dict → câu rơi về placeholder), không
    phải render thành `"0 VND"`. Lý do là một ca THẬT đã xảy ra, không phải phòng xa: khi
    `auto_approve_min_vnd` biến mất khỏi `assumptions` thì `auto_approve_min` fail-closed về 0
    (D-121 — `seed_from_lab` từng xoá đúng nút này mỗi lần reseed). Lúc đó `bounds_ok` VẪN True
    (0 ≤ 0 ≤ max) nên không có biến thể nào bắt được, và câu khách đọc sẽ là "khoản trong hạn mức
    **0 VND** được duyệt ngay" — vô nghĩa với người đọc và trông như lỗi hiển thị trong đúng cái
    ca mà tầng-1 tự động đã CHẾT sạch. Placeholder thì có người nhìn ra ngay."""
    if policy is None:
        return {}
    out: dict[str, str] = {}
    for token, key in _CLAIM_TOKEN_SOURCE.items():
        amount = policy.get(key)
        if not isinstance(amount, (int, float)) or amount <= 0:
            continue
        out[token] = _fmt_vnd_short(float(amount))
    return out


def _render_claim(text: str, tokens: dict[str, str]) -> str | None:
    """Thay `{token}` bằng số sống. `None` = KHÔNG render được → caller phải về placeholder.

    Dùng regex chứ KHÔNG `str.format`: `.format` nổ trên mọi dấu ngoặc lạ trong câu tiếng Việt và
    còn mở đường truy cập thuộc tính (`{a.b}`) từ một chuỗi mà người-không-phải-kỹ-sư soạn. Regex
    chỉ nhận đúng tên token đã khai. Sau khi thay còn sót `{` → coi như hỏng (fail-closed), không
    ship câu nửa vời ra cửa khách."""
    missing = [m.group(1) for m in _TOKEN_RE.finditer(text) if m.group(1) not in tokens]
    if missing:
        return None
    rendered = _TOKEN_RE.sub(lambda m: tokens[m.group(1)], text)
    return None if "{" in rendered or "}" in rendered else rendered


def build_customer_surface() -> dict[str, Any]:
    """Bản khai quyền GỌN cho KHÁCH — allowlist tường minh, dựng field-by-field.

    Trả ĐÚNG 3 khoá: `generated_at`, `wording_status`, `guarantees:[{claim_vi}]`. TUYỆT ĐỐI không
    tên tool/bảng/cơ chế, không `mechanism`/`proof_kind`/`proof_tests`/`scan`, không counters,
    không `roles`/`vo_tools`. Guard máy: `test_customer_surface_allowlist_no_internal_leak`.

    Dedupe theo `claim_vi` GIỮ THỨ TỰ: bản admin có 4 entry cùng 1 claim (4 chốt của chuỗi bằng
    chứng assessments) — khách không cần thấy 1 câu lặp 4 lần, họ cần 1 lời hứa.

    Lời hứa PHỤ THUỘC CẤU HÌNH chọn biến thể theo cấu hình sống, fail-closed về placeholder nếu
    biến thể đó chưa duyệt — xem khối comment `CUSTOMER_CLAIM_WORDING`."""
    config_keys = _config_dependent_claim_keys()
    policy = _live_policy() if config_keys else None
    variant = _tier2_variant(policy) if config_keys else ""
    tokens = _claim_tokens(policy)
    seen: set[str] = set()
    claims: list[dict[str, str]] = []
    pending = 0
    for g in GUARANTEES:
        admin_claim = g["claim_vi"]
        if admin_claim in seen:
            continue
        seen.add(admin_claim)
        entry = CUSTOMER_CLAIM_WORDING.get(admin_claim)
        if isinstance(entry, dict):
            # PHỤ THUỘC CẤU HÌNH: chỉ lấy ĐÚNG biến thể khớp cấu hình hiện hành. Thiếu → placeholder,
            # KHÔNG lùi về biến thể kia (đó sẽ là lời hứa sai với khách).
            approved = entry.get(variant) if admin_claim in config_keys else None
        else:
            approved = entry
        # Câu duyệt có thể mang token số tiền → render từ CÙNG một lần đọc cấu hình ở trên.
        # Không render được (thiếu số / số vô nghĩa) → coi như CHƯA có câu: placeholder, chứ không
        # ship câu còn `{muc_tu_dong}` trần ra cho khách đọc.
        if approved:
            approved = _render_claim(approved, tokens)
        if approved:
            claims.append({"claim_vi": approved})
        else:
            pending += 1
            # KHÔNG nhúng `admin_claim` vào đây — nó chính là thứ rò thuật ngữ nội bộ. Placeholder
            # chỉ mang SỐ THỨ TỰ để team-lead/sếp đối chiếu với bản admin khi soạn câu.
            # Lời hứa phụ thuộc cấu hình: placeholder NÓI RÕ đang chờ câu cho TRẠNG THÁI NÀO —
            # (a) team-lead nhìn ra ngay còn thiếu biến thể nào, (b) cửa khách BÁM cấu hình sống
            # ngay từ hôm nay (đổi nút → nội dung đổi), không đợi tới lúc có câu duyệt mới bám.
            # Diễn đạt cho NGƯỜI THƯỜNG — không tên nút/bảng/cơ chế (guard chống rò soát chuỗi này).
            # ⚠️ Ánh xạ ĐỦ 4 biến thể bằng dict, KHÔNG dùng `if/else` 2 nhánh: một nhánh `else`
            # sẽ nuốt `unknown` vào câu "luôn cần người duyệt" — tức là placeholder tự nó phát ra
            # ĐÚNG cái lời hứa mà `_tier2_variant` vừa từ chối phát (placeholder cũng là chữ
            # khách đọc). Biến thể lạ → mô tả trung tính, không đoán.
            if admin_claim in config_keys:
                state = _VARIANT_PENDING_STATE.get(variant, "chưa xác định")
                suffix = f" (cho trạng thái: {state})"
            else:
                suffix = ""
            claims.append(
                {"claim_vi": f"{_WORDING_PENDING_PREFIX} lời hứa #{pending} — team-lead soạn, sếp duyệt{suffix}"}
            )
    return {
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "wording_status": "pending_approval" if pending else "approved",
        "guarantees": claims,
    }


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
