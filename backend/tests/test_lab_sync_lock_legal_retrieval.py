"""[BACKEND] D-92 task ② (architect dispatch) — khoá đồng bộ LAB cho `legal` + `_retrieval`.

Context: chỉ `credit` có khoá byte-identical (`test_hotfix_f2_f3.py::test_f2_credit_section_byte_
identical_lab`) và `products`/`operations` có khoá AST (`test_products_ops_port_t123.py`).
`roles/legal/functions.py` (473 LOC, MAIN_SKILL gọi là bước "quan trọng nhất") và
`roles/_retrieval/functions.py` (311 LOC, toàn bộ tầng RAG 4 tầng) KHÔNG có khoá nào — ai sửa
tay 2 file đó, không test nào kêu, mất căn cứ "certified". File này KHÔNG sửa `roles/**` —
test đỏ vì drift thật thì BÁO architect, không tự đồng bộ.

Path pattern (REPO_ROOT/LAB_FUNCS) tái dùng NGUYÊN theo `test_hotfix_f2_f3.py`/
`test_products_ops_port_t123.py` — cùng 1 công thức, không tự chế đường dẫn khác.
"""

from __future__ import annotations

import ast
import difflib
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
LAB_FUNCS = REPO_ROOT.parent / "shb-digital-experts" / "missions" / "shb-132" / "tools" / "functions"


def _skip_if_no_lab() -> None:
    if not LAB_FUNCS.exists():
        pytest.skip("LAB sibling repo không có trên máy này (CI) — encoding utf-8 tường minh cả 2 phía")


# ── legal: byte-identical (cùng cách test_f2_credit_section_byte_identical_lab đang làm) ─────


def test_legal_functions_byte_identical_lab_except_import_and_registry():
    """legal/functions.py TỰ document ý định này ngay trong module docstring: 're-sync LAB
    nguyên bản, chỉ đổi dòng import .credit → labpack path... D-58 tinh thần: aggregate
    byte-verify vs LAB (0 hunk logic)' — test này BIẾN lời hứa đó thành khoá MÁY kiểm.

    Đoạn so (từ `def _now` — hết docstring+import — tới TRƯỚC header REGISTRY) PHẢI byte-identical
    (0 hunk logic). Docstring module + 1 dòng import (`.credit` → `roles.credit.functions`, N1
    path-adapt bắt buộc) + khối REGISTRY/SCHEMAS/ANNOTATIONS cuối file (vỏ-only plumbing, cùng
    tầng REGISTRY/SCHEMAS của credit/operations — không phải logic nghiệp vụ) là 3 chỗ KHÁC biết
    trước, KHÔNG nằm trong đoạn so."""
    _skip_if_no_lab()
    lab_lines = (LAB_FUNCS / "legal.py").read_text(encoding="utf-8").splitlines(keepends=True)
    vo_lines = (REPO_ROOT / "roles" / "legal" / "functions.py").read_text(encoding="utf-8").splitlines(keepends=True)

    lab_start = next(i for i, ln in enumerate(lab_lines) if ln.startswith("def _now"))
    vo_start = next(i for i, ln in enumerate(vo_lines) if ln.startswith("def _now"))
    vo_end = next(i for i, ln in enumerate(vo_lines) if ln.startswith("# ═"))

    lab_section = "".join(lab_lines[lab_start:]).rstrip()
    vo_section = "".join(vo_lines[vo_start:vo_end]).rstrip()
    assert vo_section == lab_section, (
        "legal.py (từ 'def _now' tới trước REGISTRY) KHÔNG byte-identical vs LAB — re-sync sai "
        "hoặc DRIFT THẬT (ai sửa tay không qua LAB-first) — BÁO architect, đừng tự sửa cho xanh."
    )


# ── _retrieval: AST-identical, ALLOWLIST đúng 1 hunk cho D-68c (deviation ĐÃ DUYỆT) ───────────

# D-68c (architect duyệt, comment tại chỗ trong roles/_retrieval/functions.py): sqlite bare-column
# `via` trong GROUP BY = chọn row TUỲ Ý (không xác định); PG bắt aggregate → vỏ đổi thành
# `MIN(via) AS via` (cùng ngữ nghĩa, khác 1 dòng SQL literal). CHỈ 1 hàm bị ảnh hưởng. KHÔNG thêm
# tên hàm khác vào set này trừ khi có deviation MỚI được architect duyệt + ghi rõ lý do (đừng để
# allowlist mở rộng lặng lẽ — đó CHÍNH LÀ lý do task này tồn tại).
_RETRIEVAL_D68C_ALLOWLIST = {"legal_related_exposure"}


def _function_ast_bodies(path: Path) -> dict[str, str]:
    """name -> ast.dump(BODY hàm, bỏ docstring) — pattern y hệt `_functions_ast_equal` trong
    test_products_ops_port_t123.py (so AST TỪNG HÀM, không so module-level — REGISTRY/SCHEMAS
    vỏ-only KHÔNG phải việc check này)."""
    src = path.read_text(encoding="utf-8")
    out: dict[str, str] = {}
    for node in ast.parse(src).body:
        if isinstance(node, ast.FunctionDef):
            body = (
                node.body[1:]
                if (node.body and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant))
                else node.body
            )
            out[node.name] = ast.dump(ast.Module(body=body, type_ignores=[]))
    return out


def _function_sources(path: Path) -> dict[str, str]:
    """name -> nguyên văn source (kể cả docstring/comment) — dùng để diff-byte đúng 1 hunk khi
    hàm nằm trong allowlist D-68c."""
    src = path.read_text(encoding="utf-8")
    lines = src.splitlines(keepends=True)
    out: dict[str, str] = {}
    for node in ast.parse(src).body:
        if isinstance(node, ast.FunctionDef):
            out[node.name] = "".join(lines[node.lineno - 1 : node.end_lineno])
    return out


def test_retrieval_functions_ast_identical_lab_except_d68c_allowlist():
    """`_retrieval` KHÔNG so byte trần (khác legal) — file có 1 deviation ĐÃ DUYỆT (D-68c). Khoá
    theo bản ĐÃ-deviate: so AST-identical TỪNG HÀM; hàm nào lệch mà KHÔNG nằm trong
    `_RETRIEVAL_D68C_ALLOWLIST` → FAIL (drift thật, chưa từng được duyệt). Hàm trong allowlist
    (chỉ `legal_related_exposure`) được xử RIÊNG: so byte, bắt buộc ĐÚNG 1 hunk (unified diff),
    và hunk đó PHẢI đúng nội dung D-68c (`MIN(via)`) — không phải allowlist ma trận rỗng che
    giấu drift khác trong CÙNG hàm."""
    _skip_if_no_lab()
    lab_path = LAB_FUNCS / "retrieval.py"
    vo_path = REPO_ROOT / "roles" / "_retrieval" / "functions.py"

    lab_ast = _function_ast_bodies(lab_path)
    vo_ast = _function_ast_bodies(vo_path)

    missing = set(lab_ast) - set(vo_ast)
    assert not missing, f"hàm LAB có, _retrieval/functions.py thiếu: {missing}"

    mismatched = {name for name in lab_ast if vo_ast[name] != lab_ast[name]}
    outside_allowlist = mismatched - _RETRIEVAL_D68C_ALLOWLIST
    assert not outside_allowlist, (
        f"hàm lệch AST NGOÀI allowlist D-68c (drift thật, chưa qua LAB-first hoặc chưa được "
        f"duyệt) — BÁO architect, đừng tự đồng bộ: {outside_allowlist}"
    )

    # allowlist PHẢI THẬT SỰ đang lệch — nếu D-68c được re-sync ngược lên LAB (hết deviation),
    # allowlist này trở thành CHE GIẤU drift tương lai thay vì ghi nhận deviation cũ → phải XOÁ.
    still_deviating = mismatched & _RETRIEVAL_D68C_ALLOWLIST
    assert still_deviating == _RETRIEVAL_D68C_ALLOWLIST, (
        f"allowlist D-68c liệt kê {_RETRIEVAL_D68C_ALLOWLIST} nhưng chỉ {still_deviating} còn "
        "thật sự lệch — hàm còn lại trong allowlist đã đồng bộ lại với LAB, XOÁ khỏi allowlist "
        "(allowlist thừa = che giấu drift tương lai)."
    )

    lab_src = _function_sources(lab_path)
    vo_src = _function_sources(vo_path)
    for name in _RETRIEVAL_D68C_ALLOWLIST:
        diff = list(difflib.unified_diff(lab_src[name].splitlines(), vo_src[name].splitlines(), lineterm="", n=0))
        hunks = [ln for ln in diff if ln.startswith("@@")]
        assert len(hunks) == 1, (
            f"allowlist D-68c '{name}' phải ĐÚNG 1 hunk, thấy {len(hunks)} — mở rộng lặng lẽ?\n" + "\n".join(diff)
        )
        changed = [ln for ln in diff if ln.startswith(("+", "-")) and not ln.startswith(("+++", "---"))]
        assert any("MIN(via)" in ln for ln in changed), (
            f"hunk allowlist '{name}' PHẢI đúng nội dung D-68c (MIN(via)) — nội dung khác lạ:\n" + "\n".join(diff)
        )


# ══════════════════════════════════════════════════════════════════════════════════════════════
# T29-4b — KHOÁ phần LỌT VÀO CONTEXT AGENT: SKILL.md + SCHEMAS
#
# VÌ SAO CÓ PHẦN NÀY: khoá cũ ở trên cố ý bỏ qua khối REGISTRY/SCHEMAS/ANNOTATIONS ("vỏ-only
# plumbing"). Đúng cho REGISTRY/ANNOTATIONS, nhưng SAI cho SCHEMAS — và đã trả giá thật: T29-4 sửa
# `wiki_search`, gõ tay `SCHEMAS_RETRIEVAL` ở bản `roles/` mà khoá VẪN XANH, hai bản lệch trong 1
# lượt. SCHEMAS là thứ MODEL ĐỌC; từ D-168 nó còn mang một LỜI HỨA HÀNH VI ("mặc định chỉ trả văn
# bản còn hiệu lực"). LAB lệch mô tả với PROD = agent trong lab được dặn khác agent chạy thật.
#
# ── TIÊU CHÍ ALLOWLIST (architect chốt — thay tiêu chí "ai-sở-hữu") ──
# Câu hỏi DUY NHẤT cho mỗi chuỗi: **"cái này có LỌT VÀO CONTEXT của agent không?"**
#   · LỌT  → KHOÁ. Gồm: `mô tả` tool · tên tham số · `default` · `values` (enum) · `desc` tham số ·
#            câu dặn khi-nào-KHÔNG-dùng · TOÀN BỘ `SKILL.md` (nó CHÍNH LÀ prompt của agent).
#   · KHÔNG lọt → được allowlist. Gồm: annotation runtime (`readOnlyHint`...), thứ tự key, tên biến
#            nội bộ, dòng import path-adapt, plumbing mount.
# Người sau kiểm được tiêu chí này BẰNG MẮT ngay tại đây — không phải đi tra chỗ khác.
# ══════════════════════════════════════════════════════════════════════════════════════════════

_SKILL_ROLES = ("credit", "legal", "operations", "products")

# D-61 (brand sweep, đã duyệt): danh xưng sản phẩm là "BANK Digital", LAB viết "SHB". LỌT context
# thật, nhưng là deviation CÓ SỐ QUYẾT ĐỊNH — allowlist bằng phép thay ĐÍCH DANH, không phải bỏ qua
# cả dòng: mọi khác biệt khác trên chính dòng đó vẫn làm khoá ĐỎ.
_BRAND_LAB, _BRAND_VO = "ngân hàng SHB", "ngân hàng BANK Digital"

# 3 dòng comment HTML được phép THÊM ở bản roles (D-61 + T12-4/D-65a). Khớp NGUYÊN VĂN — comment
# lạ/sửa chữ đều làm khoá ĐỎ (comment trong SKILL.md CŨNG lọt vào prompt, nên không được miễn chung).
_ALLOWED_SKILL_COMMENTS = frozenset(
    {
        '<!-- D-61 (brand sweep): danh xưng "SHB" → "BANK Digital" trong string user-facing. Hành vi certify',
        "KHÔNG phụ thuộc tên ngân hàng — 0 đụng luật/tiêu chí/tool, chỉ đổi chữ danh xưng. -->",
        "<!-- T12-4: block SÁCH TRA CỨU append từ LAB (bơm sau certify v3 — user chấp nhận nguyên trạng, D-65a) -->",
    }
)

# ── WAIVER: HẾT — đã ĐÓNG bằng cách DỌN, không phải bằng cách gia hạn (T29-4c) ────────────────
# `ops_my_applications` từng nằm đây: prod phơi tool, LAB có hàm nhưng chưa nối vào `tools/server.py`
# (nghi thức LAB-first làm dở giữa chừng). Architect chọn hướng (a) NỐI VÀO LAB → đã nối đủ 3 chỗ
# (REGISTRY + ANNOTATIONS + SCHEMAS), khoá xanh, waiver XOÁ. Set rỗng ở đây là CÓ Ý: nó ghi lại
# rằng đường đóng waiver đúng là "dọn cho hết lệch", không phải "nới khoá cho qua".
_SCHEMA_WAIVER: set[str] = set()

_NON_CONTEXT_KEYS = {"readOnlyHint", "destructiveHint", "idempotentHint", "openWorldHint"}


def _assigned_dict(path: Path, var: str):
    """dict literal gán cho `var` ở module-level. KHÔNG import (LAB có thể thiếu dep runtime)."""
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        targets = node.targets if isinstance(node, ast.Assign) else (
            [node.target] if isinstance(node, ast.AnnAssign) else []
        )
        for t in targets:
            if isinstance(t, ast.Name) and t.id == var and node.value is not None:
                return ast.literal_eval(node.value)
    return None


def _strip_non_context(obj):
    if isinstance(obj, dict):
        return {k: _strip_non_context(v) for k, v in obj.items() if k not in _NON_CONTEXT_KEYS}
    if isinstance(obj, list):
        return [_strip_non_context(v) for v in obj]
    return obj


def _skill_drift(lab_text: str, vo_text: str) -> list[str]:
    """Dòng lệch KHÔNG giải thích được bằng allowlist. Rỗng = sạch. (Hàm THUẦN — test 'khoá có
    răng' ở dưới bơm drift giả vào ĐÚNG hàm này, nên cái được chứng minh là cái đang chạy thật.)"""
    lab_norm = lab_text.replace(_BRAND_LAB, _BRAND_VO).splitlines()
    vo_norm = [ln for ln in vo_text.splitlines() if ln.strip() not in _ALLOWED_SKILL_COMMENTS]
    return [
        ln
        for ln in difflib.unified_diff(lab_norm, vo_norm, "LAB", "roles", lineterm="", n=0)
        if ln.startswith(("+", "-")) and not ln.startswith(("+++", "---"))
    ]


def _schema_context_drift(lab: dict, vo: dict, waived: set[str]) -> list[str]:
    """Tool lệch ở phần lọt-context. Tool trong `waived` bỏ qua (và được kiểm 'còn lệch thật' riêng).

    Duyệt theo KEY CỦA `vo`, không phải hợp của hai bên: LAB `server.py` gom SCHEMAS của CẢ 14 tool,
    còn mỗi labpack chỉ mang tool của role mình — lấy hợp thì 10 tool role-khác sẽ bị báo "vắng ở
    roles", tức khoá ĐỎ vì thiết kế đúng. `vo` là bên khai *pack này phơi tool nào*; chiều ngược lại
    (tool có ở roles mà VẮNG ở LAB — đúng ca `ops_my_applications`) VẪN bị bắt, vì nó nằm trong `vo`."""
    out = []
    for name in sorted(vo):
        if name in waived:
            continue
        a, b = _strip_non_context(lab.get(name, "<VẮNG Ở LAB>")), _strip_non_context(vo[name])
        if a != b:
            out.append(f"{name}: LAB={str(a)[:200]!r} | roles={str(b)[:200]!r}")
    return out


@pytest.mark.parametrize("role", _SKILL_ROLES)
def test_skill_md_identical_lab_except_approved_brand_sweep(role: str):
    """`SKILL.md` CHÍNH LÀ prompt của agent — lọt context 100%, nên khoá NGUYÊN VĂN, chỉ trừ đúng
    deviation đã duyệt (D-61 brand + 3 dòng comment D-61/T12-4)."""
    _skip_if_no_lab()
    lab_p = LAB_FUNCS.parent.parent / "skills" / role / "SKILL.md"
    vo_p = REPO_ROOT / "roles" / role / "SKILL.md"
    if not lab_p.exists():
        pytest.skip(f"LAB không có skills/{role}/SKILL.md")
    drift = _skill_drift(lab_p.read_text(encoding="utf-8"), vo_p.read_text(encoding="utf-8"))
    assert not drift, (
        f"SKILL.md::{role} lệch LAB ngoài deviation đã duyệt — agent LAB đang được dặn KHÁC agent "
        f"chạy thật. Sửa NGUỒN LAB rồi sync, đừng nới allowlist cho xanh:\n" + "\n".join(drift[:30])
    )


@pytest.mark.parametrize("role", _SKILL_ROLES)
def test_schemas_context_identical_lab(role: str):
    """`SCHEMAS` (mô tả tool + tham số) = thứ MODEL đọc → khoá. Nguồn LAB là `tools/server.py`."""
    _skip_if_no_lab()
    lab = _assigned_dict(LAB_FUNCS.parent / "server.py", "SCHEMAS")
    vo = _assigned_dict(REPO_ROOT / "roles" / role / "functions.py", "SCHEMAS")
    assert lab is not None and vo is not None, "không đọc được SCHEMAS literal (đổi cách khai báo?)"
    drift = _schema_context_drift(lab, {k: v for k, v in vo.items()}, _SCHEMA_WAIVER)
    assert not drift, (
        f"SCHEMAS::{role} lệch LAB ở phần LỌT CONTEXT — sửa NGUỒN LAB rồi sync:\n" + "\n".join(drift)
    )


def test_schemas_retrieval_context_identical_lab():
    """Đúng chỗ T29-4 đã lọt: `SCHEMAS_RETRIEVAL` (nguồn nằm ở `functions/retrieval.py`)."""
    _skip_if_no_lab()
    lab = _assigned_dict(LAB_FUNCS / "retrieval.py", "SCHEMAS_RETRIEVAL")
    vo = _assigned_dict(REPO_ROOT / "roles" / "_retrieval" / "functions.py", "SCHEMAS_RETRIEVAL")
    assert lab is not None and vo is not None
    drift = _schema_context_drift(lab, vo, set())
    assert not drift, "SCHEMAS_RETRIEVAL lệch LAB:\n" + "\n".join(drift)


def test_schema_waiver_entries_must_still_be_deviating():
    """Waiver PHẢI còn lệch thật. Mục đã dọn xong mà còn nằm trong waiver = **che giấu drift tương
    lai** (nó XANH, nên không ai biết) — bắt xoá ngay. Hiện `_SCHEMA_WAIVER` RỖNG: `ops_my_applications`
    đã đóng bằng cách NỐI VÀO LAB (T29-4c), không phải bằng cách gia hạn waiver.

    Test vẫn giữ khi set rỗng — nó là cái phanh cho lần thêm waiver KẾ TIẾP, không phải cho lần này."""
    _skip_if_no_lab()
    lab = _assigned_dict(LAB_FUNCS.parent / "server.py", "SCHEMAS") or {}
    for name in _SCHEMA_WAIVER:
        vo = {}
        for role in _SKILL_ROLES:
            vo.update(_assigned_dict(REPO_ROOT / "roles" / role / "functions.py", "SCHEMAS") or {})
        assert _strip_non_context(lab.get(name)) != _strip_non_context(vo.get(name)), (
            f"waiver '{name}' KHÔNG còn lệch — đã dọn xong thì XOÁ khỏi _SCHEMA_WAIVER."
        )


# ── KHOÁ CÓ RĂNG KHÔNG: tự gieo drift GIẢ, đòi khoá phải ĐỎ (bài học đồ-trang-trí T28-10) ──────


def test_lock_actually_catches_a_seeded_skill_drift():
    """Khoá xanh KHÔNG chứng minh khoá hoạt động — có thể nó xanh vì không nhìn thấy gì. Bơm drift
    giả vào ĐÚNG hàm mà test thật đang gọi, đòi nó bắt được."""
    lab = "Bạn là chuyên gia của ngân hàng SHB.\nQuy tắc: không tự tính DSCR.\n"
    assert _skill_drift(lab, lab.replace(_BRAND_LAB, _BRAND_VO)) == [], "brand sweep đã duyệt mà báo lệch"
    ban = _skill_drift(lab, lab.replace(_BRAND_LAB, _BRAND_VO).replace("không tự tính", "được tự tính"))
    assert ban, "SỬA LUẬT trong SKILL.md mà khoá KHÔNG bắt — khoá là đồ trang trí"
    assert _skill_drift(lab, lab.replace(_BRAND_LAB, _BRAND_VO) + "<!-- comment lạ -->\n"), (
        "comment LẠ thêm vào SKILL.md mà khoá không bắt (comment cũng lọt vào prompt)"
    )


def test_lock_actually_catches_a_seeded_schema_drift():
    """Đúng kịch bản đã lọt ở T29-4: đổi `mô tả`/`desc` tham số ở bản roles mà không sync LAB."""
    lab = {"t": {"mô tả": "tra cứu văn bản", "params": {"q": {"type": "string", "desc": "từ khoá"}}}}
    assert _schema_context_drift(lab, lab, set()) == []
    doi_mo_ta = {"t": {"mô tả": "tra cứu văn bản CÒN HIỆU LỰC", "params": lab["t"]["params"]}}
    d1 = _schema_context_drift(lab, doi_mo_ta, set())
    assert d1, "đổi MÔ TẢ tool mà khoá không bắt"
    them_param = {
        "t": {
            "mô tả": lab["t"]["mô tả"],
            "params": {
                "q": {"type": "string", "desc": "từ khoá"},
                "include_inactive": {"type": "boolean", "default": False},
            },
        }
    }
    d2 = _schema_context_drift(lab, them_param, set())
    assert d2, "THÊM THAM SỐ mà khoá không bắt — đúng cú T29-4 đã lọt"
    them_tool = {**lab, "t2": {"mô tả": "tool prod-only", "params": {}}}
    assert _schema_context_drift(lab, them_tool, set()), (
        "tool CÓ ở roles mà VẮNG ở LAB mà khoá không bắt — đúng ca ops_my_applications"
    )
    # annotation runtime KHÔNG lọt context → phải được bỏ qua (nếu không, khoá đỏ vì thứ vô hại)
    assert _schema_context_drift(lab, {"t": {**lab["t"], "readOnlyHint": True}}, set()) == []
