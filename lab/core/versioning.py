"""Registry version-lock (Phase A, 13/7) — version TỰ ĐỘNG từ nội dung (hash + label đọc được),
KHÔNG ai bump tay. Version tool lấy TỪ PROCESS đang phục vụ (tool server tự khai qua /health),
KHÔNG từ đĩa — để bắt "quên restart" (stale detector).

dir_sha6 = thuật toán CHUẨN, DÙNG CHUNG core + tool server (2 process, 2 bản copy — spec phải khớp
byte-for-byte, lệch 1 chi tiết = stale báo bừa). Đổi thuật toán này = đổi CẢ 2 nơi.
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path


def sha6(data: bytes) -> str:
    return hashlib.sha1(data).hexdigest()[:6]


def file_sha6(path: str | Path) -> str | None:
    p = Path(path)
    return sha6(p.read_bytes()) if p.exists() else None


def dir_sha6(root: str | Path) -> str:
    """SPEC CHUẨN (duplicate y hệt trong tools/server.py): mọi *.py dưới root (gồm subdir như
    functions/), LOẠI __pycache__/.pyc, sort theo relpath, sha1 của nối (relpath-utf8 + bytes-file),
    [:6]. Đổi = đổi cả 2 nơi, nếu không stale_tool_server báo bừa mọi call."""
    root = Path(root)
    parts = []
    for f in sorted(root.rglob("*.py"), key=lambda p: str(p.relative_to(root))):
        if "__pycache__" in f.parts:
            continue
        rel = str(f.relative_to(root))
        parts.append(rel.encode("utf-8"))
        parts.append(f.read_bytes())
    return sha6(b"".join(parts))


def skill_version(skill_path: str | Path) -> str:
    """"r7·ab12cd" — parse "round-(\\d+)" từ header SKILL.md + sha6 nội dung FILE GỐC (không hash
    skill_text runtime vì có user_context trộn vào). round không thấy → 'r?'."""
    p = Path(skill_path)
    if not p.exists():
        return "r?·______"
    raw = p.read_bytes()
    m = re.search(r"round-(\d+)", raw.decode("utf-8", "ignore"))
    return f"r{m.group(1) if m else '?'}·{sha6(raw)}"


def rubric_version(rubric_path: str | Path) -> str | None:
    """"v2·cd56ef" — parse "thước v(\\S+)" từ header rubric + sha6. None nếu file không có."""
    p = Path(rubric_path)
    if not p.exists():
        return None
    raw = p.read_bytes()
    m = re.search(r"thước v(\S+)", raw.decode("utf-8", "ignore"))
    return f"v{m.group(1) if m else '?'}·{sha6(raw)}"


# path builtins.py (anchored on __file__: core/versioning.py → core/runtime/builtins.py) — cwd-independent.
_BUILTINS_PY = Path(__file__).resolve().parent / "runtime" / "builtins.py"


def compose_tool_version(base: str | None, builtin_tools: list[str] | None) -> str | None:
    """tool_version phủ CẢ builtin (13/7 Phase-B gap): mission có builtin_tools thì thêm hậu tố
    "+b<sha6(builtins.py trên đĩa)>". Builtin do CORE nạp lúc spawn (không phải process :8950) → hash
    đĩa CHÍNH là code builtin đã chạy → ghi vào tool_version cho audit đúng.

    base = server_sha6 (served qua /health) HOẶC dir_sha6(tools/) trên đĩa. Hậu tố +b GIỐNG NHAU cả 2
    vế → khi so stale nó TRIỆT TIÊU: stale vẫn chỉ phản ánh 'process tools/ ≠ đĩa tools/', đúng nghĩa
    (builtin không do :8950 phục vụ nên :8950 không thể 'stale' vì builtin). base None → None (không chế
    ra version giả). builtin_tools rỗng/None → giữ NGUYÊN base (mission cũ không builtin: format bất biến)."""
    if base is None:
        return None
    if not builtin_tools:
        return base
    bsha = file_sha6(_BUILTINS_PY) or "______"
    return f"{base}+b{bsha}"
