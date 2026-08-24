"""[BACKEND] T23-6 món 1 — `GET /api/ready`: probe tổng hợp (Gate 1 integration).

Lý do thiết kế + luật chống rò ở docstring `app/api/ready.py` (không lặp ở đây).

Test qua TestClient (in-process, KHÔNG mở port — CLAUDE.md §1: e2e mới đánh :8888). Nhóm test:
1. Shape + HTTP 200 ở CẢ hai trạng thái (ok lẫn degraded) — probe không được 500.
2. **Chống rò** — bề mặt CÔNG KHAI (không auth), nên soát chuỗi cả response.
3. Từng thành phần hỏng → đúng thành phần đó degraded, các thành phần khác KHÔNG bị kéo theo.
"""

from __future__ import annotations

import json

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

_COMPONENTS = {"database", "migration", "providers", "roles"}


def _get() -> dict:
    r = client.get("/api/ready")
    assert r.status_code == 200, f"probe PHẢI luôn 200, nhận {r.status_code}"
    return r.json()


def test_ready_shape_and_components():
    """Shape ổn định + đủ 4 thành phần. Không auth (probe gọi được khi hệ đang hỏng)."""
    body = _get()
    assert set(body) == {"ready", "status", "components"}
    assert isinstance(body["ready"], bool)
    assert body["status"] in {"ok", "degraded"}
    assert {c["name"] for c in body["components"]} == _COMPONENTS
    for c in body["components"]:
        assert set(c) == {"name", "status", "detail"}
        assert c["status"] in {"ok", "degraded"}
        assert c["detail"], "mỗi thành phần phải có câu mô tả, không để rỗng"


def test_ready_no_auth_required():
    """KHÔNG cookie/token → vẫn 200. Probe mà đòi auth thì lúc auth hỏng sẽ mất luôn khả năng chẩn."""
    r = client.get("/api/ready")
    assert r.status_code == 200


def test_ready_true_when_all_ok_on_healthy_env():
    """Môi trường dev lành → ready=true. Nếu đỏ ở đây thì CHÍNH môi trường đang hỏng (đọc
    `components` xem cái nào) — đừng nới test."""
    body = _get()
    assert body["ready"] is True, f"môi trường không lành: {body['components']}"
    assert body["status"] == "ok"


def test_ready_stays_200_and_reports_degraded_when_db_down(monkeypatch):
    """DB chết → HTTP vẫn 200, `ready=false`, thành phần `database` degraded. **Không 500** — 500
    làm probe mất đúng thông tin cần nhất (cái nào hỏng) vào đúng lúc cần nhất."""
    import psycopg2

    import app.api.ready as ready_mod

    def _boom(*a, **k):
        raise psycopg2.OperationalError("could not connect to server: host=10.0.0.9 user=bankuser password=hunter2")

    monkeypatch.setattr(psycopg2, "connect", _boom)
    body = _get()
    assert body["ready"] is False and body["status"] == "degraded"
    db = next(c for c in body["components"] if c["name"] == "database")
    assert db["status"] == "degraded"
    assert ready_mod is not None


def test_ready_never_leaks_internals(monkeypatch):
    """**GUARD CHÍNH** — bề mặt công khai. Ép DB lỗi với message CHỨA host/user/password thật, rồi
    soát TOÀN BỘ response: không được có mảnh nào của chuỗi lỗi đó, không base_url, không tên
    provider, không traceback. Đây là bẫy ghi sẵn ở handoff/03 nhóm A."""
    import psycopg2

    secret_bits = ("10.0.0.9", "bankuser", "hunter2", "could not connect", "OperationalError", "Traceback")

    def _boom(*a, **k):
        raise psycopg2.OperationalError(
            "could not connect to server: host=10.0.0.9 user=bankuser password=hunter2 (OperationalError)"
        )

    monkeypatch.setattr(psycopg2, "connect", _boom)
    payload = json.dumps(_get(), ensure_ascii=False)
    for bit in secret_bits:
        assert bit not in payload, f"/api/ready rò chi tiết nội bộ: {bit!r}"

    # và ở trạng thái LÀNH cũng không được lộ tên provider / base_url
    monkeypatch.undo()
    payload_ok = json.dumps(_get(), ensure_ascii=False)
    from app.orch.providers import providers

    for p in providers.public_view():
        assert p["name"] not in payload_ok, f"/api/ready rò TÊN provider: {p['name']}"
    for bad in ("base_url", "http://", "https://", "api_key", "sk-"):
        assert bad not in payload_ok, f"/api/ready rò {bad!r}"


def test_degraded_component_does_not_drag_others(monkeypatch):
    """Providers hỏng → CHỈ `providers` degraded; `roles` (không phụ thuộc) vẫn ok. Probe phải
    khoanh được vùng hỏng, không nhuộm đỏ toàn bộ (nếu không thì nó vô dụng cho chẩn đoán)."""
    from app.orch import providers as prov

    class _Boom:
        def public_view(self):
            raise RuntimeError("providers.yaml hỏng")

    monkeypatch.setattr(prov, "providers", _Boom())
    body = _get()
    by_name = {c["name"]: c for c in body["components"]}
    assert by_name["providers"]["status"] == "degraded"
    assert by_name["roles"]["status"] == "ok", "roles không dính gì tới providers, không được đỏ lây"
    assert body["ready"] is False


def test_zero_enabled_providers_is_degraded(monkeypatch):
    """Registry nạp ĐƯỢC nhưng 0 provider bật → vẫn degraded (nạp được ≠ phục vụ được)."""
    from app.orch import providers as prov

    class _Empty:
        def public_view(self):
            return []

    monkeypatch.setattr(prov, "providers", _Empty())
    by_name = {c["name"]: c for c in _get()["components"]}
    assert by_name["providers"]["status"] == "degraded"


def test_health_endpoint_unchanged(monkeypatch):
    """`/api/health` GIỮ NGUYÊN hợp đồng cũ (`{"ok": true}` hằng số, không chạm DB) — probe cũ của
    k8s/uptime đang trỏ vào đó. Kể cả khi DB chết, `/api/health` vẫn 200 ok:true."""
    import psycopg2

    def _boom(*a, **k):
        raise psycopg2.OperationalError("db down")

    monkeypatch.setattr(psycopg2, "connect", _boom)
    r = client.get("/api/health")
    assert r.status_code == 200 and r.json() == {"ok": True}
