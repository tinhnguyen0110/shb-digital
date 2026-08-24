"""Helper module cho T22-5 guard (`test_prompt_schema_drift.py`) — tách riêng để file test giữ
≤400 LOC (chuẩn PROD §C). Xem docstring module `test_prompt_schema_drift.py` cho TOÀN BỘ lý do
thiết kế (nguồn sự thật, vì sao chỉ quét string literal, tool-shape/near-miss, cutoff). File này
CHỈ chứa implementation — không lặp lại giải thích ở đây, tránh 2 nguồn sự thật cho cùng 1 lý do.
"""

from __future__ import annotations

import ast
import difflib
import importlib
import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]  # backend/tests/.. -> backend, .. -> repo root
ROLES_DIR = REPO_ROOT / "roles"

_TOOL_SHAPE_RE = re.compile(r"\b[a-z][a-z0-9_]*(?=\()")
_NEAR_MISS_RE = re.compile(r"\b[a-z][a-z0-9]*(?:_[a-z0-9]+)+\b")
_NEAR_MISS_CUTOFF = 0.85  # xem docstring test_prompt_schema_drift.py — ratio thật đo 0.882


# ── nguồn sự thật: role toolpack (REGISTRY/SCHEMAS) ───────────────────────────────────────────


def _known_role_dirs() -> list[str]:
    """Tên role THẬT — động theo `roles/<role>/functions.py`, loại thư mục bắt đầu `_`
    (`_retrieval` = toolpack nội bộ CHUNG, không phải role dispatch được — cùng quy ước
    `app/orch/providers.py::_known_role_names`, KHÔNG import chéo module đó để tránh phụ thuộc
    ngoài scope T22-5)."""
    if not ROLES_DIR.is_dir():
        return []
    return sorted(
        d.name
        for d in ROLES_DIR.iterdir()
        if d.is_dir() and not d.name.startswith("_") and (d / "functions.py").exists()
    )


def skip_if_no_roles() -> None:
    if not _known_role_dirs():
        pytest.skip("roles/ không có role nào import được trên máy này — bỏ qua guard (không fail giả)")


def collect_known_tools_and_params() -> tuple[set[str], set[str]]:
    """{tên tool}, {tên tham số} từ TOÀN BỘ `roles/<role>/functions.py` import được. Role lỗi
    import (LAB sibling thiếu, hoặc role dở dang) → bỏ qua role đó, không chặn toàn guard.
    `mount_role.py` đã insert REPO_ROOT vào sys.path lúc module đó được import — import nó TRƯỚC
    để tái dùng side-effect này thay vì tự chế path lần 2 (D-DRY)."""
    from app.mount.mount_role import ROLES_DIR as _  # noqa: F401 — side-effect: REPO_ROOT lên sys.path

    tools: set[str] = set()
    params: set[str] = set()
    for role in _known_role_dirs():
        try:
            mod = importlib.import_module(f"roles.{role}.functions")
        except Exception:  # noqa: BLE001 — role lỗi import KHÔNG chặn guard (defensive dispatch)
            continue
        registry = getattr(mod, "REGISTRY", None) or {}
        schemas = getattr(mod, "SCHEMAS", None) or {}
        tools.update(registry.keys())
        for tool_name in registry:
            spec = schemas.get(tool_name) or {}
            params.update((spec.get("params") or {}).keys())  # thiếu "params" → 0 param, không KeyError
    return tools, params


def collect_vo_tools() -> set[str]:
    """VO_TOOLS = tên tool VỎ mount (orch + common) — bóc phần sau `mcp__<server>__` từ
    `ORCH_ALLOWED`/`COMMON_ALLOWED` THẬT (SDK allowed_tools), KHÔNG gõ tay danh sách song song."""
    from app.orch.common_tools import COMMON_ALLOWED
    from app.orch.orch_tools import ORCH_ALLOWED

    names: set[str] = set()
    for full in (*ORCH_ALLOWED, *COMMON_ALLOWED):
        for prefix in ("mcp__orch__", "mcp__common__"):
            if full.startswith(prefix):
                names.add(full[len(prefix) :])
                break
    return names


# ── text VỎ sở hữu — bóc CHỈ literal prompt ────────────────────────────────────────────────────


def _literal_text(node: ast.AST | None) -> str:
    """Constant(str) → value nguyên văn. JoinedStr (f-string) → nối CÁC ĐOẠN Constant giữa `{}`,
    BỎ QUA FormattedValue (biến runtime, không phải prompt tĩnh — vd `{role}` trong
    `f"...{role}..."`). Node khác/None → ''."""
    if node is None:
        return ""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        return "".join(v.value for v in node.values if isinstance(v, ast.Constant) and isinstance(v.value, str))
    return ""


def extract_prompt_text(source: str) -> str:
    """Bóc literal prompt từ 1 file .py VỎ: CHỈ string/f-string là operand TRỰC TIẾP của
    `return`/`Assign`/`AugAssign` — xem docstring `test_prompt_schema_drift.py` (lý do đầy đủ)."""
    tree = ast.parse(source)
    parts: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Return):
            t = _literal_text(node.value)
        elif isinstance(node, (ast.Assign, ast.AugAssign)):
            t = _literal_text(node.value)
        else:
            continue
        if t:
            parts.append(t)
    return "\n".join(parts)


def skill_present_files() -> list[Path]:
    """`roles/*/SKILL.present.md` hiện có — KHÔNG phải mọi role đều có file này (D-36: chỉ VỎ
    viết KHI cần nudge riêng — operations/products hiện CHƯA có, bình thường, không phải lỗi)."""
    if not ROLES_DIR.is_dir():
        return []
    return sorted(ROLES_DIR.glob("*/SKILL.present.md"))


def collect_scanned_texts() -> dict[str, str]:
    """{nhãn file → text đã bóc}. `main_skill.py`/`main_prompts.py` qua `extract_prompt_text`
    (utf-8 tường minh); `roles/*/SKILL.present.md` đọc NGUYÊN VĂN (markdown thuần, không code
    Python lẫn vào — không cần bóc). File không tồn tại → bỏ qua (không nổ, không fail giả)."""
    out: dict[str, str] = {}
    py_targets = [
        REPO_ROOT / "backend" / "app" / "orch" / "main_skill.py",
        REPO_ROOT / "backend" / "app" / "orch" / "main_prompts.py",
    ]
    for path in py_targets:
        if not path.exists():
            continue
        out[str(path.relative_to(REPO_ROOT))] = extract_prompt_text(path.read_text(encoding="utf-8"))
    for path in skill_present_files():
        out[str(path.relative_to(REPO_ROOT))] = path.read_text(encoding="utf-8")
    return out


# ── (A) tool-shape ─────────────────────────────────────────────────────────────────────────────


def find_tool_shape_violations(
    texts: dict[str, str], known_tools: set[str], vo_tools: set[str]
) -> list[tuple[str, str]]:
    """[(file, token)] — token đứng NGAY TRƯỚC `(` mà KHÔNG ∈ KNOWN_TOOLS ∪ VO_TOOLS."""
    allowed = known_tools | vo_tools
    out: list[tuple[str, str]] = []
    for label, text in texts.items():
        if not text:
            continue
        for m in _TOOL_SHAPE_RE.finditer(text):
            token = m.group(0)
            if token not in allowed:
                out.append((label, token))
    return out


# ── (B) near-miss ───────────────────────────────────────────────────────────────────────────────


def find_near_miss_violations(
    texts: dict[str, str],
    known_tools: set[str],
    known_params: set[str],
    vo_tools: set[str],
    cutoff: float = _NEAR_MISS_CUTOFF,
) -> list[tuple[str, str, str]]:
    """[(file, token, gợi_ý)] — token snake_case KHÔNG thuộc bất kỳ tập nào NHƯNG gần (difflib,
    cutoff) 1 tên thật → nghi gõ sai. Không gần cái nào → bỏ qua im lặng (thiết kế — xem docstring
    `test_prompt_schema_drift.py`)."""
    known = known_tools | known_params | vo_tools
    out: list[tuple[str, str, str]] = []
    for label, text in texts.items():
        if not text:
            continue
        for m in _NEAR_MISS_RE.finditer(text):
            token = m.group(0)
            if token in known:
                continue
            hits = difflib.get_close_matches(token, known, n=1, cutoff=cutoff)
            if hits:
                out.append((label, token, hits[0]))
    return out


def format_tool_shape_failures(violations: list[tuple[str, str]]) -> str:
    lines = [f"{f}: gọi '{t}(...)' — '{t}' KHÔNG có trong SCHEMAS/REGISTRY hay VO_TOOLS thật" for f, t in violations]
    return "Tool KHÔNG TỒN TẠI được prompt gọi (tool-shape):\n" + "\n".join(lines)


def format_near_miss_failures(violations: list[tuple[str, str, str]]) -> str:
    lines = [f"{f}: '{t}' không có trong SCHEMAS/REGISTRY — có phải ý là '{s}'?" for f, t, s in violations]
    return "Near-miss tên tool/tham số (nghi gõ sai):\n" + "\n".join(lines)
