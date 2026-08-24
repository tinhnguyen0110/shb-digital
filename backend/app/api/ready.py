"""Ready router (T23-6 món 1) — `GET /api/ready`: health probe TỔNG HỢP, công khai.

Khác `GET /api/health` (đã có): `health` chỉ nói "process còn sống" (`{"ok": true}` hằng số, không
chạm gì) — đủ cho liveness probe, KHÔNG đủ để biết hệ có PHỤC VỤ ĐƯỢC không. `ready` kiểm 4 thành
phần thật: DB · migration · provider registry · LAB roles. Giữ NGUYÊN `/api/health` (k8s/uptime cũ
đang trỏ vào; đổi nó = đổi hợp đồng ngoài).

── LUẬT RÒ RỈ (bẫy ghi sẵn ở `handoff/03-pr9-danh-gia.md` nhóm A) ─────────────────────────────
Endpoint này KHÔNG auth (probe phải gọi được khi hệ đang hỏng, mà lúc hỏng thì auth có thể chính là
thứ hỏng). Nên nó là **bề mặt công khai** → CẤM tuyệt đối: tên key/secret, `base_url`, chuỗi lỗi DB
thô (chứa host/user/password), traceback, tên bảng. CHỈ trả: tên thành phần + `ok|degraded` +
1 câu tiếng Việt trung tính. Cùng kỷ luật `Providers.public_view()`.
Guard máy: `tests/test_ready_t236.py::test_ready_never_leaks_internals`.

── VÌ SAO KHÔNG FAIL-CLOSED Ở ĐÂY ────────────────────────────────────────────────────────────
Mọi thứ khác trong hệ fail-closed (không chắc → từ chối). Probe thì NGƯỢC: nhiệm vụ của nó là
BÁO ĐÚNG TRẠNG THÁI, không phải bảo vệ gì. Thành phần lỗi → `degraded` + vẫn trả **HTTP 200** với
`ready:false`, KHÔNG raise/500 — 500 làm probe mất luôn thông tin "cái nào hỏng", đúng lúc cần nó
nhất. Đây là ngoại lệ CÓ CHỦ Ý của §5, ghi rõ ở đây để sau không ai "sửa cho nhất quán".
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from app.mount import role_introspect

router = APIRouter(prefix="/api/ready", tags=["ready"])

_OK = "ok"
_DEGRADED = "degraded"


def _component(name: str, status: str, detail: str) -> dict[str, str]:
    """1 dòng thành phần. `detail` LUÔN là câu trung tính do TA viết — KHÔNG BAO GIỜ nhét
    `str(exception)` vào (đó là đường rò host/user/password/schema ra ngoài)."""
    return {"name": name, "status": status, "detail": detail}


def _check_db() -> dict[str, str]:
    """DB có nối được + query được không. Lỗi → câu trung tính, KHÔNG kèm chuỗi lỗi psycopg2."""
    import psycopg2

    from app.db.config import DATABASE_URL

    conn = None
    try:
        conn = psycopg2.connect(DATABASE_URL, connect_timeout=3)
        with conn.cursor() as cur:
            cur.execute("SELECT 1")
            cur.fetchone()
        return _component("database", _OK, "Kết nối và truy vấn được")
    except Exception:  # noqa: BLE001 — probe KHÔNG được sập; chi tiết lỗi ở log server, không ra response
        return _component("database", _DEGRADED, "Không kết nối/truy vấn được cơ sở dữ liệu")
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:  # noqa: BLE001
                pass


def _check_migration() -> dict[str, str]:
    """DB đã ở revision HEAD chưa (schema khớp code chưa). So `alembic_version` trong DB với head
    của thư mục migrations. Lệch → degraded + nói RÕ là "chưa nâng cấp", KHÔNG in revision id
    (id không bí mật nhưng cũng không giúp người ngoài, và nó là chi tiết nội bộ)."""
    import psycopg2

    from app.db.config import DATABASE_URL

    conn = None
    try:
        from alembic.config import Config
        from alembic.script import ScriptDirectory

        cfg = Config(str(role_introspect.REPO_ROOT / "backend" / "alembic.ini"))
        cfg.set_main_option("script_location", str(role_introspect.REPO_ROOT / "backend" / "app" / "db" / "migrations"))
        heads = set(ScriptDirectory.from_config(cfg).get_heads())

        conn = psycopg2.connect(DATABASE_URL, connect_timeout=3)
        with conn.cursor() as cur:
            cur.execute("SELECT version_num FROM alembic_version")
            current = {r[0] for r in cur.fetchall()}
    except Exception:  # noqa: BLE001
        return _component("migration", _DEGRADED, "Không xác định được phiên bản lược đồ dữ liệu")
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:  # noqa: BLE001
                pass

    if not current:
        return _component("migration", _DEGRADED, "Cơ sở dữ liệu chưa chạy nâng cấp lược đồ")
    if current != heads:
        return _component("migration", _DEGRADED, "Lược đồ dữ liệu chưa ở phiên bản mới nhất")
    return _component("migration", _OK, "Lược đồ ở phiên bản mới nhất")


def _check_providers() -> dict[str, str]:
    """Registry provider nạp được + có ≥1 provider BẬT. Chỉ đếm — KHÔNG liệt tên, KHÔNG base_url,
    KHÔNG has_key (số lượng đã đủ để biết 'có phục vụ được không')."""
    try:
        from app.orch.providers import providers

        count = len(providers.public_view())
    except Exception:  # noqa: BLE001
        return _component("providers", _DEGRADED, "Không nạp được cấu hình nhà cung cấp mô hình")
    if count == 0:
        return _component("providers", _DEGRADED, "Không có nhà cung cấp mô hình nào đang bật")
    return _component("providers", _OK, f"{count} nhà cung cấp đang bật")


def _check_roles() -> dict[str, str]:
    """LAB roles nạp đủ chưa: mỗi thư mục `roles/<role>/` import được và có REGISTRY không rỗng.
    Role lỗi → degraded + ĐẾM (không nêu tên role lỗi ra bề mặt công khai; tên role không phải bí
    mật nhưng danh sách 'phòng ban nào đang hỏng' là thông tin vận hành, để trong log/admin)."""
    try:
        names = role_introspect.known_role_dirs()
    except Exception:  # noqa: BLE001
        return _component("roles", _DEGRADED, "Không đọc được danh mục chuyên gia")
    if not names:
        return _component("roles", _DEGRADED, "Không tìm thấy chuyên gia nào")
    loaded = 0
    for role in names:
        try:
            mod = role_introspect.role_module(role)
            if getattr(mod, "REGISTRY", None):
                loaded += 1
        except Exception:  # noqa: BLE001
            continue
    if loaded != len(names):
        return _component("roles", _DEGRADED, f"Chỉ {loaded}/{len(names)} chuyên gia nạp được")
    return _component("roles", _OK, f"{loaded} chuyên gia nạp đủ")


def build_ready() -> dict[str, Any]:
    """Chạy 4 check, gộp kết quả. `ready` = MỌI thành phần ok. Không cache — probe phải nói trạng
    thái LÚC GỌI, không phải lúc boot."""
    components = [_check_db(), _check_migration(), _check_providers(), _check_roles()]
    ready = all(c["status"] == _OK for c in components)
    return {
        "ready": ready,
        "status": _OK if ready else _DEGRADED,
        "components": components,
    }


@router.get("")
async def get_ready() -> dict[str, Any]:
    """Probe tổng hợp — LUÔN HTTP 200 (kể cả degraded), đọc `ready`/`status` trong body. Xem
    docstring module cho lý do không-fail-closed và luật chống rò."""
    return build_ready()
