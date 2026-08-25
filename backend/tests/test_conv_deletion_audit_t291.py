"""[BACKEND] T29-1 — xoá conversation phải để lại vết AI XOÁ.

Lỗ (quét T28-2 §3): `DELETE /api/conversations/{id}` xoá `messages`+`cards`+`tasks`+`conv` và cố ý
GIỮ audit (`tool_calls` + phiếu đã quyết, D-67) — thiết kế đúng — nhưng **không ghi ai bấm xoá**.
Nội dung hội thoại biến mất mà sổ không chỉ ra được người thực hiện.

Khác D-159 một điểm: ở đây vết đi qua **API có auth** nên `deleted_by` là TÀI KHOẢN thật từ claims
— được phép nói "ai". (`assumption_changes.db_user` chỉ là user PG dùng chung nên D-159 phải tự
giới hạn ở "lúc nào / từ gì sang gì".)
"""

from __future__ import annotations

import psycopg2
from fastapi.testclient import TestClient

from app.db.config import DATABASE_URL
from app.main import app

from .conftest import requires_test_db

client = TestClient(app)


def _admin():
    return client.post("/api/auth/login", json={"username": "admin", "password": "admin"}).cookies


def _trail(conv_id: str) -> list[tuple]:
    c = psycopg2.connect(DATABASE_URL)
    try:
        with c.cursor() as cur:
            cur.execute(
                "SELECT deleted_by, owner_id, n_messages, n_cards, n_tasks, deleted_at "
                "FROM conversation_deletions WHERE conv_id=%s",
                (conv_id,),
            )
            return cur.fetchall()
    finally:
        c.close()


@requires_test_db
def test_delete_via_api_leaves_who_and_when():
    """**Ca trung tâm**: xoá qua API → vết mang TÀI KHOẢN bấm + thời điểm."""
    cid = client.post("/api/conversations", json={"title": "T29-1 xoá"}, cookies=_admin()).json()["id"]
    assert client.delete(f"/api/conversations/{cid}", cookies=_admin()).status_code == 200

    rows = _trail(cid)
    assert len(rows) == 1, f"xoá ca mà sổ có {len(rows)} dòng vết"
    deleted_by, owner_id, _n_msg, _n_card, _n_task, deleted_at = rows[0]
    assert deleted_by == "admin", f"vết ghi sai tài khoản: {deleted_by!r}"
    assert owner_id, "vết không ghi ai SỞ HỮU ca bị xoá"
    assert deleted_at is not None


@requires_test_db
def test_trail_counts_what_the_delete_swept_away():
    """Đếm TRƯỚC khi xoá — đọc sổ sau này biết cú xoá cuốn đi bao nhiêu, không chỉ biết "có xoá".
    (Đếm sau khi xoá thì luôn ra 0, tức con số vô nghĩa mà nhìn vẫn như có dữ liệu.)"""
    cid = client.post("/api/conversations", json={"title": "T29-1 đếm"}, cookies=_admin()).json()["id"]
    c = psycopg2.connect(DATABASE_URL)
    c.autocommit = True
    try:
        with c.cursor() as cur:
            for i in range(3):
                cur.execute(
                    "INSERT INTO messages(conv_id, ts, sender, content) VALUES (%s, now(), 'user', %s)",
                    (cid, f"tin {i}"),
                )
    finally:
        c.close()

    client.delete(f"/api/conversations/{cid}", cookies=_admin())
    rows = _trail(cid)
    assert rows and rows[0][2] == 3, f"vết ghi n_messages={rows[0][2] if rows else '∅'}, kỳ vọng 3"


@requires_test_db
def test_authz_unchanged_and_no_trail_when_delete_refused():
    """Thêm vết KHÔNG được nới authz, và **cú xoá bị từ chối thì KHÔNG được để lại vết** — vết phải
    tương ứng việc ĐÃ XẢY RA, không phải việc đã THỬ. Ca người khác → 404-hide (giữ nguyên D-56)."""
    cid = client.post("/api/conversations", json={"title": "T29-1 authz"}, cookies=_admin()).json()["id"]
    r = client.post("/api/auth/login", json={"username": "user", "password": "user"})
    if r.status_code != 200:  # môi trường không có account 'user' → bỏ nhánh này, không fail giả
        client.delete(f"/api/conversations/{cid}", cookies=_admin())
        return
    other = client.delete(f"/api/conversations/{cid}", cookies=r.cookies)
    assert other.status_code == 404, f"user khác xoá được ca admin: {other.status_code}"
    assert _trail(cid) == [], "cú xoá BỊ TỪ CHỐI vẫn để lại vết — vết phải khớp việc đã xảy ra"
    client.delete(f"/api/conversations/{cid}", cookies=_admin())


@requires_test_db
def test_delete_of_missing_conversation_writes_nothing():
    """404 (ca không tồn tại) → 0 vết. Cùng luật: sổ ghi việc ĐÃ XẢY RA."""
    ghost = "00000000-0000-0000-0000-0000000000ff"
    assert client.delete(f"/api/conversations/{ghost}", cookies=_admin()).status_code == 404
    assert _trail(ghost) == []
