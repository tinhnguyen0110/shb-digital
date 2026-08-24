"""surface_introspect.py (T26-3) — KHỐI 1-3 của tờ khai quyền: đọc CODE THẬT ra từng dòng tool.

Tách khỏi `agent_surface.py` (836 LOC, waiver S24/S25) — **refactor THUẦN, 0 đổi hành vi**. Ranh
giới: file này trả lời *"tool nào tồn tại, nó chỉ-đọc hay có-ghi, nó chạm bảng nào"*; phần *"hệ
CAM KẾT gì và chứng minh ra sao"* ở `surface_guarantees.py`; phần lắp ráp ở `agent_surface.py`.

── KHỐI 2 (chỉ-đọc hay có-khoá) ──
2 đường ĐỘC LẬP rồi ĐỐI CHIẾU: (i) khai báo `ANNOTATIONS[tool]["readOnlyHint"]` (None nếu LAB
không khai) · (ii) suy từ SQL — quét literal là ARG của BẤT KỲ lời gọi nào trong thân hàm
(`_call_arg_sql_literals`: bắt cả `conn.execute("...")` LẪN mẫu THẬT chiếm đa số trong roles/**:
`_one(conn, "SELECT...", args)`/`_rows(...)`, helper per-file bọc `.execute()` mà SQL literal nằm
Ở ĐIỂM GỌI helper — lọc chỉ theo `.execute()` trực tiếp bỏ sót gần hết bảng thật, đã xác nhận
bằng dry-run T23-1a), phân loại write bằng CHÍNH regex `pg_adapter._WRITE_HEAD_RE` dùng để CHẶN
GHI (1 nguồn duy nhất → không lệch định nghĩa "thế nào là câu ghi" giữa nơi CHẶN và nơi KHAI).
Lệch (`declared_read_only=True` nhưng `write=True`) → `mismatch:true`, KHÔNG tự chọn bên nào đúng.

── KHỐI 3 (chạm bảng nào) — CHỐNG "SỐ ĐẸP MÀ SAI" ──
`inspect.getsource(fn)` một mình KHÔNG đủ khi fn gọi hàm khác cùng codebase (ca thật:
`legal_classify_profile` gọi 4 hàm cùng file + `credit_assess` — trích nguyên 1 hàm ra 2 bảng
trong khi bảng thật rộng hơn nhiều). Xử: BFS theo lời gọi, chặn `max_depth`, CHỈ đi vào target có
`__module__` thuộc `app.`/`roles.`, có cycle-guard. `tables_source` khai TRUNG THỰC có follow hay
không — KHÔNG bao giờ ngụ ý "đã trích đủ" khi chỉ trích 1 hàm. Tool GATED có REGISTRY fn là STUB
`raise` → Khối 3 CỘNG THÊM extract từ `GATED_TOOLS[name]`. Ra 0 bảng → `"không trích được"`, CẤM
mảng rỗng im lặng (mảng rỗng đọc thành "tool này không chạm bảng nào" là nói dối).

`tables_source` là chuỗi CHỈ ĐỂ HIỂN THỊ (value-space MỞ) — KHÔNG bao giờ là đầu vào rẽ nhánh
(architect T23-1a bắt được ca FE rẽ nhánh trên chuỗi này, giấu mất 2 tool nhạy nhất). Field
MÁY-ĐỌC để rẽ nhánh: `tables_known` (True=TỐT) và `tables_possibly_incomplete` (True=CẢNH BÁO) —
⚠️ 2 field NGƯỢC POLARITY (architect chốt giữ tên, tránh rename churn); `tables_known=False` KHÔNG
tự kéo `possibly_incomplete=True` (2 bucket khác nhau, không lẫn).
"""

from __future__ import annotations

import ast
import inspect
import re
import textwrap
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
