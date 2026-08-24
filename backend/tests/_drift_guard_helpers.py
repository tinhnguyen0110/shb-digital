"""Helper module cho T22-5 guard (`test_prompt_schema_drift.py`) — tách riêng để file test giữ
≤400 LOC (chuẩn PROD §C). Xem docstring module `test_prompt_schema_drift.py` cho TOÀN BỘ lý do
thiết kế (nguồn sự thật, vì sao chỉ quét string literal, tool-shape/near-miss, cutoff). File này
CHỈ chứa implementation — không lặp lại giải thích ở đây, tránh 2 nguồn sự thật cho cùng 1 lý do.

T23-1a (agent-surface) cần ĐÚNG primitive "đọc REGISTRY/SCHEMAS/tool VỎ" này — phần KHÔNG phụ
thuộc pytest đã chuyển xuống `app/mount/role_introspect.py` (production, T23-1a import thẳng);
file này giữ lại CHỈ phần test-coupled (`skip_if_no_roles` dùng `pytest.skip`) + delegate MỎNG
sang module kia (KHÔNG re-export tĩnh — hàm ở đây gọi `role_introspect.xxx()` mỗi lần, để
monkeypatch `role_introspect.ROLES_DIR` trong test có tác dụng thật; re-export tĩnh sẽ đóng băng
giá trị lúc import, monkeypatch vô hiệu)."""

from __future__ import annotations

import ast
import difflib
import re
from pathlib import Path

import pytest

from app.mount import role_introspect

REPO_ROOT = Path(__file__).resolve().parents[2]  # backend/tests/.. -> backend, .. -> repo root
ROLES_DIR = REPO_ROOT / "roles"

_TOOL_SHAPE_RE = re.compile(r"\b[a-z][a-z0-9_]*(?=\()")
_NEAR_MISS_RE = re.compile(r"\b[a-z][a-z0-9]*(?:_[a-z0-9]+)+\b")
_NEAR_MISS_CUTOFF = 0.85  # xem docstring test_prompt_schema_drift.py — ratio thật đo 0.882


# ── nguồn sự thật: role toolpack (REGISTRY/SCHEMAS) — delegate MỎNG sang role_introspect ──────


def _known_role_dirs() -> list[str]:
    return role_introspect.known_role_dirs()


def skip_if_no_roles() -> None:
    if not _known_role_dirs():
        pytest.skip("roles/ không có role nào import được trên máy này — bỏ qua guard (không fail giả)")


def collect_known_tools_and_params() -> tuple[set[str], set[str]]:
    return role_introspect.collect_known_tools_and_params()


def collect_vo_tools() -> set[str]:
    """VO_TOOLS = tên tool VỎ mount (orch + common) — set phẳng (khác `role_introspect.
    vo_tools_by_server()` giữ cả `server`; guard T22-5 chỉ cần TÊN để so khớp near-miss/tool-shape,
    không cần phân biệt orch/common)."""
    return {t["name"] for t in role_introspect.vo_tools_by_server()}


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
