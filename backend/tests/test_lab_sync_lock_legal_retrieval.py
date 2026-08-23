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
