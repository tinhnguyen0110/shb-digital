"""[BACKEND] T25-1 — POST và PATCH /api/conversations phải kiểm provider/model BẰNG NHAU.

Finding frontend S24: `POST` NHẬN model rác (lưu vào DB, lượt sau mới chết ~4s ở tầng provider),
`PATCH` cùng model đó trả `400 bad_model` ngay. **Tạo thì lọt, sửa thì chặn** — hai cửa của cùng
một tài nguyên nói hai luật khác nhau, và cửa lỏng hơn lại là cửa người dùng đi qua trước.

Cách chữa KHÔNG phải chép thêm vế `model` sang POST (hai bản copy rồi sẽ trôi khỏi nhau lần sau)
mà là cho POST gọi CHUNG `_validate_provider_model` với PATCH. Vì thế test nặng nhất ở đây là
`test_post_and_patch_agree_on_every_bad_input` — nó khoá **sự BẰNG NHAU**, không khoá từng cửa
riêng lẻ: chỉ khoá "POST giờ chặn model rác" thì lần sau ai đó sửa luật ở một cửa, hai cửa lại
lệch mà mọi test vẫn xanh.
"""

from __future__ import annotations

import psycopg2
import pytest
from fastapi.testclient import TestClient

from app.db.config import DATABASE_URL
from app.main import app

from .conftest import requires_db

client = TestClient(app)

# Bộ đầu vào SAI — dùng cho CẢ HAI cửa để so kết quả (xem test parity).
BAD_INPUTS = [
    ({"provider": "ghost-x"}, "bad_provider"),
    ({"model": "khong-ton-tai-model"}, "bad_model"),
    ({"provider": "zai", "model": "gpt-5.5"}, "bad_model"),  # gpt là của wrap, không phải zai
]


def _admin():
    return client.post("/api/auth/login", json={"username": "admin", "password": "admin"}).cookies


def _cleanup(conv_id: str | None) -> None:
    if not conv_id:
        return
    c = psycopg2.connect(DATABASE_URL)
    c.autocommit = True
    try:
        with c.cursor() as cur:
            cur.execute("DELETE FROM conversations WHERE id::text=%s", (conv_id,))
    finally:
        c.close()


def _post(payload: dict):
    return client.post("/api/conversations", json={"title": "T25-1", **payload}, cookies=_admin())


# ── (1) POST giờ chặn đúng chỗ trước đây lọt ───────────────────────────────────────────────────


@requires_db
@pytest.mark.parametrize(("payload", "code"), BAD_INPUTS)
def test_post_rejects_bad_provider_or_model(payload, code):
    """Trước T25-1, ca `model` rác trả **201** và nằm trong DB tới lượt sau mới chết."""
    r = _post(payload)
    assert r.status_code == 400, f"{payload} vẫn lọt: {r.status_code} {r.text[:200]}"
    body = r.json()
    assert body["code"] == code
    assert set(body) >= {"code", "message", "hint", "retryable"}  # envelope 4-field (SPEC §5)


@requires_db
def test_post_bad_model_writes_nothing():
    """Fail LOUD **và** fail SẠCH: 400 rồi thì KHÔNG được có ca nào nằm lại trong DB. (Bug cũ tệ
    gấp đôi vì nó vừa nhận vừa LƯU — lỗi hiện ra ở lượt sau, xa chỗ gây.)"""
    before = _count_convs()
    r = _post({"model": "khong-ton-tai-model"})
    assert r.status_code == 400
    assert _count_convs() == before, "POST hỏng vẫn đẻ ra ca trong DB"


def _count_convs() -> int:
    c = psycopg2.connect(DATABASE_URL)
    try:
        with c.cursor() as cur:
            cur.execute("SELECT count(*) FROM conversations")
            return int(cur.fetchone()[0])
    finally:
        c.close()


# ── (2) BẰNG NHAU — test quan trọng nhất file này ──────────────────────────────────────────────


@requires_db
@pytest.mark.parametrize(("payload", "code"), BAD_INPUTS)
def test_post_and_patch_agree_on_every_bad_input(payload, code):
    """**Bất biến thật sự của T25-1**: cùng một đầu vào sai → HAI cửa trả CÙNG một `code`.

    Khoá sự BẰNG NHAU chứ không khoá từng cửa: nếu mai ai đó nới/siết luật ở một cửa thôi, test
    "POST chặn model rác" vẫn xanh trong khi hệ đã lệch trở lại — đúng cái bug này."""
    post_res = _post(payload)
    cid = None
    try:
        ok = _post({})  # ca sạch để PATCH
        cid = ok.json()["id"]
        patch_res = client.patch(f"/api/conversations/{cid}", json=payload, cookies=_admin())
        assert post_res.status_code == patch_res.status_code == 400, (
            f"POST={post_res.status_code} PATCH={patch_res.status_code} cho cùng input {payload}"
        )
        assert post_res.json()["code"] == patch_res.json()["code"] == code
    finally:
        _cleanup(cid)


# ── (3) KHÔNG siết quá tay — cửa hợp lệ phải vẫn mở ────────────────────────────────────────────


@requires_db
@pytest.mark.parametrize("payload", [{}, {"provider": "zai"}, {"provider": "zai", "model": "glm-4.6"}])
def test_post_still_accepts_valid_input(payload):
    """Chiều ngược của phanh: siết chết mọi thứ cũng làm test "chặn" xanh. Phải chứng minh cửa
    hợp lệ VẪN MỞ, không chỉ chứng minh cửa sai đã đóng."""
    cid = None
    try:
        r = _post(payload)
        assert r.status_code == 201, r.text[:200]
        cid = r.json()["id"]
    finally:
        _cleanup(cid)


@requires_db
def test_error_forcing_tool_local_provider_survives_the_fix():
    """**KHOÁ ĐỒ NGHỀ ĐO — đọc trước khi siết validate thêm lần nữa.**

    Cú vá này giết đường ép-lượt-lỗi cũ của tester (model rác qua POST). Đồ nghề THAY THẾ là
    `local/qwen3:8b`: **hợp lệ** với validate (provider `local` nằm trong `public_view()`) nhưng
    lượt chạy chết chắc vì hai lớp cục bộ, độc lập nhau — `.env` không có `LOCAL_KEY`
    (`providers.py` raise ngay lúc resolve env, chưa chạm mạng) và cổng 11434 không ai nghe.

    Test này khoá vế ĐẦU: `local` phải TIẾP TỤC được nhận ở cả POST. Nếu ai đó "siết cho chặt"
    bằng cách đòi `has_key=True` khi validate thì đồ nghề đo biến mất **âm thầm** — mọi test khác
    vẫn xanh, chỉ có tester mất cách ép lượt lỗi và không hiểu vì sao. Muốn siết thật thì phải
    sửa test này một cách CÓ Ý THỨC và cấp đồ nghề thay thế trước.

    (Vế SAU — lượt thật chết đúng envelope — do tester đo trong cửa sổ `shb` của nó, không đo ở
    đây: unit test không gọi runtime thật. Và đồ nghề phụ thuộc TRẠNG THÁI MÁY nên phải kiểm tại
    thời điểm dùng: `ss -ltn | grep 11434`.)"""
    from app.orch.providers import providers as _providers

    view = _providers.public_view()
    local = next((p for p in view if p["name"] == "local"), None)
    assert local is not None, "provider 'local' rơi khỏi public_view → đồ nghề ép lỗi của tester chết"
    assert "qwen3:8b" in local["models"]

    cid = None
    try:
        r = _post({"provider": "local", "model": "qwen3:8b"})
        assert r.status_code == 201, f"validate đã siết quá tay, giết đồ nghề đo: {r.text[:200]}"
        cid = r.json()["id"]
    finally:
        _cleanup(cid)
