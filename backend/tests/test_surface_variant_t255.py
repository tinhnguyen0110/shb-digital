"""[BACKEND] T25-5 — `conversations.surface` + system-prompt variant cho bề mặt widget.

Quan sát S24: trợ lý trong widget nhúng mời khách "xem tờ trình trên canvas" — bề mặt đó KHÔNG có
canvas. Hứa thứ không tồn tại (họ D-128), nguồn là PROMPT nên chữa cũng ở prompt.

Hai nhóm đo TÁCH BẠCH:
· **hợp đồng API** — cột/validate/nơi field xuất hiện (cần DB);
· **prompt variant** — thuần hàm, không DB: ca 'embed' được thêm ĐÚNG một đoạn, ca 'full' giữ
  prompt **y hệt cũ** (bench/đối chứng không được lệch vì một tính năng chỉ liên quan widget).
"""

from __future__ import annotations

import psycopg2
import pytest
from fastapi.testclient import TestClient

from app.db.config import DATABASE_URL
from app.main import app
from app.orch.main_prompts import surface_prompt_suffix

from .conftest import requires_db

client = TestClient(app)


def _admin():
    return client.post("/api/auth/login", json={"username": "admin", "password": "admin"}).cookies


def _post(payload: dict):
    return client.post("/api/conversations", json={"title": "T25-5", **payload}, cookies=_admin())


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


# ── (1) prompt variant — THUẦN HÀM, không DB ───────────────────────────────────────────────────


def test_embed_surface_forbids_pointing_at_canvas():
    out = surface_prompt_suffix("embed")
    assert out, "ca embed KHÔNG được thêm gì → lỗi gốc còn nguyên"
    assert "canvas" in out and "không tồn tại" in out
    assert "Trình bày TRỌN VẸN" in out


@pytest.mark.parametrize("surface", ["full", None, "", "EMBED", "widget", "embed "])
def test_non_embed_surface_adds_nothing(surface):
    """**Bất biến quan trọng nhất của T25-5**: mọi thứ KHÔNG PHẢI đúng chữ `'embed'` → chuỗi rỗng,
    tức prompt ca thường giữ **byte-for-byte** như trước. Một tính năng chỉ phục vụ widget mà làm
    lệch prompt mặc định thì mọi số bench trước đó thành vô nghĩa.

    Kể cả giá trị LẠ (`'widget'`, `'EMBED'`, có khoảng trắng thừa) cũng về rỗng chứ không nổ:
    validate đã chặn ở cửa API, tới đây mà lạ nghĩa là dữ liệu cũ/ngoại lệ — im lặng giữ mặc định
    là đúng, làm sập lượt chat của khách vì một chuỗi trình bày thì không."""
    assert surface_prompt_suffix(surface) == ""


# ── (2) hợp đồng API ───────────────────────────────────────────────────────────────────────────


@requires_db
def test_default_surface_is_full_for_old_clients():
    """Client cũ KHÔNG gửi `surface` → 'full'. 0 đổi hành vi."""
    cid = None
    try:
        r = _post({})
        assert r.status_code == 201, r.text[:200]
        cid = r.json()["id"]
        assert r.json()["surface"] == "full"
    finally:
        _cleanup(cid)


@requires_db
def test_embed_surface_round_trips_through_post_get_and_list():
    """`surface` phải có mặt ở **POST response, GET /{id} VÀ LIST** — không chỉ POST.

    Vì sao cả ba (frontend nêu): thiếu ở GET/LIST thì mọi chỗ đọc phải `?? 'full'` — đúng lớp bug
    D-128 ("field hợp đồng vắng mặt biến thành khẳng định an toàn mặc định"); và tester cần đọc
    được bề mặt ở GET để phân nhóm khi đo, thay vì đoán qua tiêu đề ca."""
    cid = None
    try:
        created = _post({"surface": "embed"})
        assert created.status_code == 201
        cid = created.json()["id"]
        assert created.json()["surface"] == "embed"

        got = client.get(f"/api/conversations/{cid}", cookies=_admin())
        assert got.json()["conversation"]["surface"] == "embed", "GET /{id} thiếu surface"

        listed = client.get("/api/conversations", cookies=_admin()).json()
        row = next((c for c in listed if c["id"] == cid), None)
        assert row is not None and row["surface"] == "embed", "LIST thiếu surface"
    finally:
        _cleanup(cid)


@requires_db
def test_unknown_surface_rejected_not_silently_stored():
    """Từ điển HỮU HẠN. Nhận bừa rồi lưu thì DB có rác và lượt sau mới lộ — đúng lỗi POST-nhận-
    model-rác vừa vá ở T25-1, không lặp lại ngay trong cùng một file."""
    before = _count_convs()
    r = _post({"surface": "canvas-co-that-khong"})
    assert r.status_code == 400
    body = r.json()
    assert body["code"] == "bad_surface"
    assert set(body) >= {"code", "message", "hint", "retryable"}
    assert _count_convs() == before, "surface rác bị từ chối nhưng ca vẫn được tạo"


def _count_convs() -> int:
    c = psycopg2.connect(DATABASE_URL)
    try:
        with c.cursor() as cur:
            cur.execute("SELECT count(*) FROM conversations")
            return int(cur.fetchone()[0])
    finally:
        c.close()


@requires_db
def test_patch_cannot_change_surface():
    """Bề mặt là thuộc tính LÚC SINH: prompt đã dựng theo nó, lịch sử lượt trước đã nói theo nó.
    Cho đổi thì phải định nghĩa "ca nửa full nửa embed" nghĩa là gì — cấm thì không ai phải trả
    lời câu đó. Và từ chối phải TƯỜNG MINH: không khai field thì pydantic bỏ qua, client nhận
    'empty_patch' trong khi vừa gửi một field, rồi đi tìm bug ở chỗ khác."""
    cid = None
    try:
        cid = _post({"surface": "embed"}).json()["id"]
        r = client.patch(f"/api/conversations/{cid}", json={"surface": "full"}, cookies=_admin())
        assert r.status_code == 400
        assert r.json()["code"] == "surface_immutable"
        after = client.get(f"/api/conversations/{cid}", cookies=_admin()).json()
        assert after["conversation"]["surface"] == "embed", "PATCH bị từ chối nhưng giá trị vẫn đổi"
    finally:
        _cleanup(cid)


@requires_db
def test_surface_column_is_not_null_so_nobody_needs_a_default_fallback():
    """Chọn `NOT NULL DEFAULT 'full'` là có chủ đích: cột nullable thì MỌI chỗ đọc phải `?? 'full'`
    và chỉ cần một chỗ quên là sinh bug D-128. Khoá bằng máy để không ai "nới cho tiện" sau này."""
    c = psycopg2.connect(DATABASE_URL)
    try:
        with c.cursor() as cur:
            cur.execute(
                "SELECT is_nullable, column_default FROM information_schema.columns "
                "WHERE table_name='conversations' AND column_name='surface'"
            )
            is_nullable, default = cur.fetchone()
            cur.execute("SELECT count(*) FROM conversations WHERE surface IS NULL")
            n_null = cur.fetchone()[0]
    finally:
        c.close()
    assert is_nullable == "NO"
    assert default and "full" in default
    assert n_null == 0, "có ca surface NULL — backfill hụt"


# ── (3) KHOÁ HÌNH DẠNG RESPONSE — sinh ra từ một vụ đối-chiếu-lời-khai ─────────────────────────


@requires_db
def test_get_detail_is_nested_and_list_is_flat():
    """**Khoá hình dạng, vì đúng chỗ này đã tốn một vòng tranh luận bằng trí nhớ.**

    Backend báo "GET có trả `surface`", tester đo "GET KHÔNG trả `surface`" — **cả hai ĐÚNG**:
    `GET /{id}` trả shape LỒNG `{conversation, messages, tasks, cards}` nên `surface` nằm ở
    `conversation.surface` và ở ROOT thì không có; còn `GET /` (LIST) trả MẢNG PHẲNG nên `surface`
    nằm thẳng trên từng phần tử. Hai endpoint, hai hình dạng — ai soát root của detail sẽ kết luận
    "thiếu field" một cách hoàn toàn hợp lý.

    Test này biến hợp đồng đó thành thứ MÁY khẳng định, để lần sau không ai phải tranh luận bằng
    trí nhớ (cùng tinh thần D-141b "mốc giờ tường minh", lần này áp cho hình dạng response).

    LƯU Ý CHỦ ĐÍCH — KHÔNG nhân bản `surface` lên root: nó là thuộc tính CỦA CA, đứng cùng chỗ với
    `provider`/`model`/`status` (test dưới khoá điều đó). Nhân lên root sẽ khiến nó thành field ca
    DUY NHẤT có mặt ở hai tầng, và tạo hai nguồn cho cùng một giá trị — đắt hơn cái tiện nó mua."""
    cid = None
    try:
        cid = _post({"surface": "embed"}).json()["id"]

        detail = client.get(f"/api/conversations/{cid}", cookies=_admin()).json()
        assert set(detail) == {"conversation", "messages", "tasks", "cards"}, (
            "hợp đồng GET detail đổi — FE/tester đang đọc theo shape cũ"
        )
        assert "surface" not in detail, "surface bị nhân lên ROOT → 2 nguồn cho 1 giá trị"
        assert detail["conversation"]["surface"] == "embed"

        listed = client.get("/api/conversations", cookies=_admin()).json()
        assert isinstance(listed, list), "LIST phải là mảng PHẲNG"
        row = next(c for c in listed if c["id"] == cid)
        assert row["surface"] == "embed", "LIST: surface phải nằm THẲNG trên phần tử"
    finally:
        _cleanup(cid)


@requires_db
def test_surface_sits_with_its_siblings_not_somewhere_new():
    """`surface` phải nằm ĐÚNG chỗ các thuộc tính ca khác nằm (`provider`/`model`/`status`) — ở CẢ
    hai endpoint. Đây là lý do KHÔNG nhân nó lên root: chỗ của nó đã có sẵn và nhất quán."""
    cid = None
    try:
        cid = _post({"surface": "embed"}).json()["id"]
        conv_detail = client.get(f"/api/conversations/{cid}", cookies=_admin()).json()["conversation"]
        conv_list = next(c for c in client.get("/api/conversations", cookies=_admin()).json() if c["id"] == cid)
        for where, conv in (("GET detail", conv_detail), ("LIST", conv_list)):
            missing = {"provider", "model", "status", "surface"} - set(conv)
            assert not missing, f"{where} thiếu {missing} — hai đường serialize đã trôi khỏi nhau"
    finally:
        _cleanup(cid)
