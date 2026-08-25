"""[T29-4b bước (a) QUÉT] Liệt kê MỌI chỗ labpack `roles/**` lệch LAB ở phần LỌT VÀO CONTEXT agent.

Chạy: `uv run --project backend python scripts/scan_lab_context_drift.py` (từ gốc repo).

Đây là **máy quét, KHÔNG phải khoá** — nó chỉ in ra, không fail, không sửa gì. Trình tự architect
chốt: **QUÉT → DỌN → MỚI BẬT**. Lỗ mở đã lâu nên nhiều khả năng không chỉ một chỗ lệch; bật khoá
cứng khi đang đỏ hàng loạt sẽ đẻ ra áp lực "nới allowlist cho qua demo", mà khoá-bị-nới-để-qua-cửa
là khoá chết-mà-vẫn-xanh.

── TIÊU CHÍ (architect chốt, thay tiêu chí "ai-sở-hữu") ──
Câu hỏi DUY NHẤT cho mỗi chuỗi: **"cái này có LỌT VÀO CONTEXT của agent không?"**
  · LỌT  → phải KHOÁ: `mô tả` tool · tên tham số · `default` · `values` (enum) · `desc` tham số ·
           câu dặn khi-nào-KHÔNG-dùng · toàn bộ `SKILL.md` (nó CHÍNH LÀ prompt của agent).
  · KHÔNG lọt → được allowlist: annotation runtime (`readOnlyHint`), thứ tự key, tên biến nội bộ,
           dòng import path-adapt, plumbing mount.

── BẢN ĐỒ NGUỒN (đo, không đoán) ──
  `roles/<r>/SKILL.md`                    ← LAB `skills/<r>/SKILL.md`
  `roles/<r>/functions.py`::SCHEMAS       ← LAB `tools/server.py`::SCHEMAS   (aggregate)
  `roles/_retrieval/functions.py`::SCHEMAS_RETRIEVAL ← LAB `functions/retrieval.py`
"""

from __future__ import annotations

import ast
import difflib
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]  # scripts/ nằm ở GỐC repo (cùng chỗ demo_preflight.py)
LAB = REPO_ROOT.parent / "shb-digital-experts" / "missions" / "shb-132"
ROLES = ("credit", "legal", "operations", "products")

# Khoá NGOÀI context — lệch ở đây không tính là drift context (xem tiêu chí trên).
_NON_CONTEXT_KEYS = {"readOnlyHint", "destructiveHint", "idempotentHint", "openWorldHint"}


def _assigned_dict(path: Path, var: str) -> dict[str, Any] | None:
    """Lấy dict literal gán cho `var` ở module-level, KHÔNG import file (LAB có thể thiếu dep)."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in tree.body:
        targets = []
        if isinstance(node, ast.Assign):
            targets = node.targets
        elif isinstance(node, ast.AnnAssign):
            targets = [node.target]
        else:
            continue
        for t in targets:
            if isinstance(t, ast.Name) and t.id == var and node.value is not None:
                try:
                    return ast.literal_eval(node.value)
                except ValueError:
                    return None
    return None


def _strip_non_context(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {k: _strip_non_context(v) for k, v in obj.items() if k not in _NON_CONTEXT_KEYS}
    if isinstance(obj, list):
        return [_strip_non_context(v) for v in obj]
    return obj


def _diff_tool_spec(name: str, lab: Any, vo: Any) -> list[str]:
    """Chỉ ra ĐÍCH DANH field lệch, để người đọc tự phán 'lọt context hay không' bằng mắt."""
    out: list[str] = []
    if not isinstance(lab, dict) or not isinstance(vo, dict):
        return [f"    {name}: kiểu spec khác nhau ({type(lab).__name__} vs {type(vo).__name__})"]
    for key in sorted(set(lab) | set(vo)):
        a, b = lab.get(key, "<VẮNG>"), vo.get(key, "<VẮNG>")
        if a == b:
            continue
        if key == "params" and isinstance(a, dict) and isinstance(b, dict):
            for p in sorted(set(a) | set(b)):
                pa, pb = a.get(p, "<VẮNG>"), b.get(p, "<VẮNG>")
                if pa != pb:
                    out.append(f"    {name}.params.{p}:\n      LAB : {pa!r}\n      roles: {pb!r}")
        else:
            out.append(f"    {name}.{key}:\n      LAB : {str(a)[:300]!r}\n      roles: {str(b)[:300]!r}")
    return out


def scan() -> list[str]:
    findings: list[str] = []

    # ── 1. SKILL.md — 100% là context (nó là prompt của agent) ────────────────────────────────
    print("\n### 1. SKILL.md (roles/<r>/SKILL.md  vs  LAB skills/<r>/SKILL.md)")
    for role in ROLES:
        vo_p = REPO_ROOT / "roles" / role / "SKILL.md"
        lab_p = LAB / "skills" / role / "SKILL.md"
        if not vo_p.exists() or not lab_p.exists():
            print(f"  · {role:11s} BỎ QUA (thiếu file: vo={vo_p.exists()} lab={lab_p.exists()})")
            continue
        vo_t, lab_t = vo_p.read_text(encoding="utf-8"), lab_p.read_text(encoding="utf-8")
        if vo_t == lab_t:
            print(f"  · {role:11s} KHỚP")
            continue
        d = list(difflib.unified_diff(lab_t.splitlines(), vo_t.splitlines(), "LAB", "roles", lineterm="", n=0))
        nhunk = sum(1 for ln in d if ln.startswith("@@"))
        nline = sum(1 for ln in d if ln.startswith(("+", "-")) and not ln.startswith(("+++", "---")))
        print(f"  · {role:11s} ❗LỆCH — {nhunk} hunk / {nline} dòng")
        for ln in d[:40]:
            print(f"      {ln}")
        findings.append(f"SKILL.md::{role} ({nhunk} hunk, {nline} dòng)")

    # ── 2. SCHEMAS aggregate — mô tả tool + tham số = context ─────────────────────────────────
    print("\n### 2. SCHEMAS (roles/<r>/functions.py  vs  LAB tools/server.py)")
    lab_schemas = _assigned_dict(LAB / "tools" / "server.py", "SCHEMAS") or {}
    print(f"  (LAB tools/server.py::SCHEMAS đọc được {len(lab_schemas)} tool)")
    for role in ROLES:
        vo_schemas = _assigned_dict(REPO_ROOT / "roles" / role / "functions.py", "SCHEMAS")
        if vo_schemas is None:
            print(f"  · {role:11s} BỎ QUA (không đọc được SCHEMAS literal)")
            continue
        bad: list[str] = []
        for name in sorted(vo_schemas):
            if name not in lab_schemas:
                bad.append(f"    {name}: CÓ ở roles, VẮNG ở LAB server.py")
                continue
            a = _strip_non_context(lab_schemas[name])
            b = _strip_non_context(vo_schemas[name])
            if a != b:
                bad.extend(_diff_tool_spec(name, a, b))
        if bad:
            print(f"  · {role:11s} ❗LỆCH {len(bad)} field:")
            print("\n".join(bad[:40]))
            findings.append(f"SCHEMAS::{role} ({len(bad)} field)")
        else:
            print(f"  · {role:11s} KHỚP ({len(vo_schemas)} tool)")

    # ── 3. SCHEMAS_RETRIEVAL — nguồn nằm ở functions/retrieval.py ─────────────────────────────
    print("\n### 3. SCHEMAS_RETRIEVAL (roles/_retrieval  vs  LAB functions/retrieval.py)")
    lab_r = _assigned_dict(LAB / "tools" / "functions" / "retrieval.py", "SCHEMAS_RETRIEVAL") or {}
    vo_r = _assigned_dict(REPO_ROOT / "roles" / "_retrieval" / "functions.py", "SCHEMAS_RETRIEVAL") or {}
    bad = []
    for name in sorted(set(lab_r) | set(vo_r)):
        a, b = _strip_non_context(lab_r.get(name)), _strip_non_context(vo_r.get(name))
        if a != b:
            bad.extend(_diff_tool_spec(name, a, b))
    if bad:
        print(f"  ❗LỆCH {len(bad)} field:")
        print("\n".join(bad[:40]))
        findings.append(f"SCHEMAS_RETRIEVAL ({len(bad)} field)")
    else:
        print(f"  KHỚP ({len(vo_r)} tool)")

    return findings


if __name__ == "__main__":
    if not LAB.exists():
        print(f"LAB không có trên máy này: {LAB}")
        sys.exit(0)
    found = scan()
    print("\n" + "=" * 78)
    if found:
        print(f"TỔNG: {len(found)} MỤC LỆCH — phải DỌN (sync về LAB) hoặc ghi waiver-có-hạn ĐÍCH DANH")
        for f in found:
            print(f"  ❗ {f}")
    else:
        print("TỔNG: 0 mục lệch — sạch, đủ điều kiện BẬT khoá cứng.")
    print("=" * 78)
