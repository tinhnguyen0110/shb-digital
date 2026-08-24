"""role_introspect.py — primitive đọc REGISTRY/SCHEMAS/ANNOTATIONS + tool VỎ, DÙNG CHUNG bởi
T22-5 (`tests/_drift_guard_helpers.py`) và T23-1a (`app/mount/agent_surface.py`).

Sản xuất (production code, app/) — KHÔNG phụ thuộc pytest (khác `_drift_guard_helpers.py`,
phần đó là test-only và import NGƯỢC lên module này, đúng hướng kiến trúc: "shared xuống app/,
test import lên" — architect chốt T23-1a). CHỈ đọc `roles/**` — N1 không cấm đọc, chỉ cấm sửa.
"""

from __future__ import annotations

import importlib
from pathlib import Path
from typing import Any

# repo root = 3 cấp lên từ backend/app/mount/ ; roles/ tại repo root (D-08/D-26 layout) — CÙNG
# công thức REPO_ROOT với mount_role.py (không tự chế lần 2).
REPO_ROOT = Path(__file__).resolve().parents[3]
ROLES_DIR = REPO_ROOT / "roles"


def known_role_dirs() -> list[str]:
    """Tên role THẬT — động theo `roles/<role>/functions.py`, loại thư mục bắt đầu `_`
    (`_retrieval` = toolpack nội bộ CHUNG, không phải role dispatch được — cùng quy ước
    `app/orch/providers.py::_known_role_names`)."""
    if not ROLES_DIR.is_dir():
        return []
    return sorted(
        d.name
        for d in ROLES_DIR.iterdir()
        if d.is_dir() and not d.name.startswith("_") and (d / "functions.py").exists()
    )


def role_module(role: str) -> Any:
    """`roles.<role>.functions` đã import (side-effect: đảm bảo REPO_ROOT trên sys.path — import
    `app.mount.mount_role` trước tiên để tái dùng insert đó, KHÔNG tự chế path lần 2)."""
    from app.mount.mount_role import ROLES_DIR as _  # noqa: F401 — side-effect: REPO_ROOT lên sys.path

    return importlib.import_module(f"roles.{role}.functions")


def collect_known_tools_and_params() -> tuple[set[str], set[str]]:
    """{tên tool}, {tên tham số} từ TOÀN BỘ `roles/<role>/functions.py` import được. Role lỗi
    import (LAB sibling thiếu, hoặc role dở dang) → bỏ qua role đó, không chặn caller."""
    tools: set[str] = set()
    params: set[str] = set()
    for role in known_role_dirs():
        try:
            mod = role_module(role)
        except Exception:  # noqa: BLE001 — role lỗi import KHÔNG chặn caller (defensive)
            continue
        registry = getattr(mod, "REGISTRY", None) or {}
        schemas = getattr(mod, "SCHEMAS", None) or {}
        tools.update(registry.keys())
        for tool_name in registry:
            spec = schemas.get(tool_name) or {}
            params.update((spec.get("params") or {}).keys())  # thiếu "params" → 0 param, không KeyError
    return tools, params


def vo_tools_by_server() -> list[dict[str, str]]:
    """[{name, server}] — tool VỎ mount (orch + common), bóc phần sau `mcp__<server>__` từ
    `ORCH_ALLOWED`/`COMMON_ALLOWED` THẬT (SDK allowed_tools) — KHÔNG gõ tay danh sách song song.
    `server` giữ lại (khác `_drift_guard_helpers.collect_vo_tools` — set phẳng không cần server)
    vì Khối 1 (T23-1a) cần phân biệt tool orch vs common trên tờ khai."""
    from app.orch.common_tools import COMMON_ALLOWED
    from app.orch.orch_tools import ORCH_ALLOWED

    out: list[dict[str, str]] = []
    for full in ORCH_ALLOWED:
        if full.startswith("mcp__orch__"):
            out.append({"name": full[len("mcp__orch__") :], "server": "orch"})
    for full in COMMON_ALLOWED:
        if full.startswith("mcp__common__"):
            out.append({"name": full[len("mcp__common__") :], "server": "common"})
    return out
