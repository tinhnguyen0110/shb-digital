"""[BACKEND] T29-2 — `auth_events`: sự kiện vào/ra hệ có vết, BEST-EFFORT.

Lỗ (quét T28-2 §4): login/logout không để vết nào; `otp_challenges` chỉ giữ challenge nên biết
*mã đã dùng* mà không biết *phiên nào cấp cho ai lúc nào*.

⚠️ HƯỚNG FAIL **NGƯỢC** T29-1/D-159 và đó là trọng tâm test file này: knob là nút tiền, xoá ca là
hành động huỷ dữ liệu → fail-closed. Còn login là **CỬA VÀO toàn hệ** → best-effort: sổ vết hỏng
thì **đăng nhập vẫn phải chạy**, nếu không thì mất luôn khả năng vào sửa chính cái sổ đang hỏng.
"""

from __future__ import annotations

import psycopg2
from fastapi.testclient import TestClient

from app.auth import events as auth_events
from app.db.config import DATABASE_URL
from app.main import app

from .conftest import requires_test_db

client = TestClient(app)


def _events(since_id: int = 0) -> list[tuple]:
    c = psycopg2.connect(DATABASE_URL)
    try:
        with c.cursor() as cur:
            cur.execute("SELECT id, user_id, event, source FROM auth_events WHERE id>%s ORDER BY id", (since_id,))
            return cur.fetchall()
    finally:
        c.close()


def _max_id() -> int:
    c = psycopg2.connect(DATABASE_URL)
    try:
        with c.cursor() as cur:
            cur.execute("SELECT coalesce(max(id), 0) FROM auth_events")
            return int(cur.fetchone()[0])
    finally:
        c.close()


@requires_test_db
def test_password_login_leaves_an_event():
    mark = _max_id()
    assert client.post("/api/auth/login", json={"username": "admin", "password": "admin"}).status_code == 200
    rows = _events(mark)
    assert any(e == "login" and s == "password" for _i, _u, e, s in rows), f"không thấy vết login: {rows}"


@requires_test_db
def test_logout_leaves_an_event_even_without_a_session():
    """Logout KHÔNG đòi auth (idempotent) nên thường không biết `user_id` → ghi NULL. Vẫn phải có
    dòng: *"có người bấm thoát lúc này"* tự nó là dữ kiện; bỏ dòng là mất luôn cả dữ kiện đó."""
    mark = _max_id()
    assert client.post("/api/auth/logout").status_code == 200
    rows = _events(mark)
    assert any(e == "logout" for _i, _u, e, _s in rows), f"không thấy vết logout: {rows}"


@requires_test_db
def test_failed_login_leaves_no_event():
    """Vết ghi việc ĐÃ XẢY RA (đăng nhập THÀNH CÔNG), không ghi việc đã THỬ — cùng luật T29-1.
    Trộn "ai đó đoán sai mật khẩu" vào cùng bảng với "ai đó đã vào" làm hỏng chính câu hỏi mà sổ
    sinh ra để trả lời. (Muốn đếm đăng-nhập-hỏng thì đó là bảng/mục đích KHÁC.)"""
    mark = _max_id()
    r = client.post("/api/auth/login", json={"username": "admin", "password": "sai-mat-khau"})
    assert r.status_code >= 400
    assert [x for x in _events(mark) if x[2] == "login"] == [], "đăng nhập HỎNG mà vẫn ghi vết login"


@requires_test_db
def test_no_secret_ever_lands_in_the_trail():
    """CHỈ ghi sự kiện: không OTP/token/mật khẩu/hash/cookie. Quét cả bảng, không chỉ dòng mới."""
    c = psycopg2.connect(DATABASE_URL)
    try:
        with c.cursor() as cur:
            cur.execute("SELECT string_agg(coalesce(user_id,'')||'|'||event||'|'||source, ' ') FROM auth_events")
            blob = (cur.fetchone()[0] or "").lower()
    finally:
        c.close()
    for bad in ("password", "token", "bearer", "otp=", "hash", "cookie", "secret"):
        if bad == "password":
            continue  # `source='password'` là TÊN ĐƯỜNG hợp lệ, không phải mật khẩu
        assert bad not in blob, f"vết chứa dấu hiệu bí mật: {bad!r}"


def test_record_never_raises_even_when_db_is_gone(monkeypatch):
    """**Trọng tâm: BEST-EFFORT.** DB sổ vết chết → `record()` im lặng, KHÔNG ném. Không cần DB
    thật (monkeypatch connect) nên test này chạy được cả khi không có test-db."""

    def dead(*_a, **_k):
        raise psycopg2.OperationalError("sổ vết chết")

    monkeypatch.setattr(psycopg2, "connect", dead)
    auth_events.record(auth_events.EVENT_LOGIN, auth_events.SOURCE_OTP, "u1")  # không raise = pass


@requires_test_db
def test_login_still_works_when_the_trail_is_broken(monkeypatch):
    """Ca đắt nhất nếu làm sai: sổ vết hỏng mà **đăng nhập vẫn phải 200**. Nếu chỗ này fail-closed
    như D-159 thì một cuốn sổ phụ hỏng sẽ khoá cửa vào toàn hệ — kể cả cửa để vào sửa nó."""

    def boom(*_a, **_k):
        raise RuntimeError("ghi vết nổ")

    monkeypatch.setattr(auth_events, "record", boom)
    r = client.post("/api/auth/login", json={"username": "admin", "password": "admin"})
    assert r.status_code == 200, f"sổ vết hỏng làm CHẾT đăng nhập: {r.status_code} {r.text[:120]}"


@requires_test_db
def test_login_event_records_WHICH_user_not_just_that_someone_logged_in():
    """**Test này sinh ra từ một lỗ mà chính test file này KHÔNG bắt được.**

    Bản đầu T29-2 moi `user_id` theo khoá `id/user_id/sub` trong payload login — nhưng
    `authenticate()` trả `{token, user:{username, role}}`, **không có id**, nên vết luôn ghi
    `user_id=NULL`: sổ nói được *"có người đăng nhập"* mà **không nói được AI**, tức hụt đúng thứ
    cả cái bảng sinh ra để trả lời. `test_password_login_leaves_an_event` vẫn XANH vì nó chỉ assert
    *"có dòng vết"* — một phép đo đúng-nhưng-quá-nông. Chỉ đo LIVE mới lộ (`user=NULL`).

    Nay lấy `sub` từ chính token vừa phát. Test khoá đúng phần **NỘI DUNG** của vết, không chỉ
    sự tồn tại của nó."""
    mark = _max_id()
    r = client.post("/api/auth/login", json={"username": "admin", "password": "admin"})
    assert r.status_code == 200
    logins = [x for x in _events(mark) if x[2] == "login"]
    assert logins, "không có vết login"
    assert logins[-1][1], "vết login KHÔNG ghi user_id — sổ nói 'có người vào' mà không nói AI"


# ── T29-2b: đường GOOGLE ──────────────────────────────────────────────────────────────────────
# Đường thứ 4 (sau password/otp/logout) và là đường DUY NHẤT còn thiếu vết khi T29-2 đóng.
# Callback không gọi Google thật được trong test → thay 3 cửa I/O ra ngoài (`exchange_code`,
# `fetch_userinfo`, `upsert_google_user`) + `is_configured`. KHÔNG chạm state/CSRF: test tự đặt
# cookie state đúng như `/google/start` đã đặt, để phần chống-CSRF vẫn chạy THẬT.


def _stub_google(monkeypatch, uid: str = "999999"):
    from app.auth import google as google_oauth

    monkeypatch.setattr(google_oauth, "is_configured", lambda: True)
    monkeypatch.setattr(google_oauth, "exchange_code", lambda code: "fake-access-token")
    monkeypatch.setattr(
        google_oauth, "fetch_userinfo",
        lambda access: {"sub": "g-sub-1", "email": "t292b@example.test", "email_verified": True},
    )
    monkeypatch.setattr(
        google_oauth, "upsert_google_user",
        lambda **kw: {"id": uid, "username": "t292b@example.test", "role": "customer"},
    )
    return uid


def _callback(state: str = "st-t292b"):
    """Gọi callback với cookie state KHỚP — nhánh verify state vẫn chạy thật, chỉ là hợp lệ."""
    return client.get(
        "/api/auth/google/callback",
        params={"code": "fake-code", "state": state},
        cookies={"oauth_state": state},
        follow_redirects=False,
    )


@requires_test_db
def test_google_login_leaves_an_event(monkeypatch):
    uid = _stub_google(monkeypatch)
    mark = _max_id()
    r = _callback()
    assert r.status_code in (302, 307), f"callback không redirect: {r.status_code} {r.text[:200]}"
    rows = _events(mark)
    assert any(e == "login" and s == "google" for _i, _u, e, s in rows), f"thiếu vết google: {rows}"
    assert any(u == uid for _i, u, _e, _s in rows), f"vết không nói AI đăng nhập: {rows}"


@requires_test_db
def test_google_login_still_works_when_the_trail_is_broken(monkeypatch):
    """**Ca sống còn — BEST-EFFORT.** Sổ vết hỏng thì cửa vào hệ vẫn phải mở. Ngược hướng fail với
    knob tiền (D-159) và xoá ca (T29-1), cố ý: chặn login vì một cuốn sổ PHỤ hỏng là tự bắn vào
    chân — mất luôn khả năng vào sửa chính cái sổ đang hỏng."""
    _stub_google(monkeypatch)

    def boom(*a, **kw):
        raise RuntimeError("sổ vết chết")

    monkeypatch.setattr(auth_events, "record", boom)
    r = _callback()
    assert r.status_code in (302, 307), f"sổ vết hỏng đã CHẶN đăng nhập Google: {r.status_code}"
    from app.config import AUTH_COOKIE

    assert AUTH_COOKIE in r.headers.get("set-cookie", ""), (
        f"sổ vết hỏng làm mất cookie JWT: {r.headers.get('set-cookie')!r}"
    )


@requires_test_db
def test_google_state_mismatch_leaves_no_event(monkeypatch):
    """CSRF bị chặn = KHÔNG có phiên nào được cấp → không được có vết "đã đăng nhập". Đồng thời
    khoá luôn việc tao không làm hỏng nhánh state khi thêm hook."""
    _stub_google(monkeypatch)
    mark = _max_id()
    r = client.get(
        "/api/auth/google/callback",
        params={"code": "fake-code", "state": "state-cua-ke-tan-cong"},
        cookies={"oauth_state": "state-that-cua-nguoi-dung"},
        follow_redirects=False,
    )
    assert r.status_code == 400, f"state lệch mà vẫn qua: {r.status_code}"
    assert _events(mark) == [], "cú đăng nhập THẤT BẠI vẫn để lại vết login"


# ── T30-2 (lật một phần D-166): logout ĐỌC COOKIE để vết nói được AI thoát ─────────────────────
# D-166 bản đầu ghi `user_id=NULL` với lý do "logout không đòi auth nên không biết ai". Nhưng
# browser VẪN tự gửi cookie JWT kèm request logout — endpoint chỉ không nhận `request` nên không
# đọc. Tức **cơ chế BIẾT được mà vết KHÔNG dùng được**: đúng cái bẫy "có dòng vết ≠ dòng vết dùng
# được" mà chính D-166 rút ra, lại tự vấp. Cookie vắng/hỏng → NULL vẫn hợp lệ (thoát khi phiên đã
# hết hạn) — nhưng đó phải là NGOẠI LỆ, không phải mặc định.


@requires_test_db
def test_logout_with_cookie_records_which_user_left():
    """**Ca trung tâm.** Có phiên → vết logout phải nói ĐÚNG ai thoát, không phải NULL."""
    from app.config import AUTH_COOKIE

    r = client.post("/api/auth/login", json={"username": "admin", "password": "admin"})
    assert r.status_code == 200
    token = r.json()["token"]
    from app.auth.security import decode_token

    uid = str(decode_token(token)["sub"])

    mark = _max_id()
    assert client.post("/api/auth/logout", cookies={AUTH_COOKIE: token}).status_code == 200
    rows = [r for r in _events(mark) if r[2] == "logout"]
    assert rows, "không có vết logout"
    assert any(u == uid for _i, u, _e, _s in rows), (
        f"vết logout vẫn NULL dù cookie có mặt — cơ chế biết được mà vết không dùng được: {rows}"
    )


@requires_test_db
def test_logout_without_cookie_still_records_with_null_user():
    """Ngoại lệ HỢP LỆ: không cookie (phiên hết hạn / đã xoá) → NULL, nhưng VẪN phải có dòng —
    'có người bấm thoát lúc này' tự nó là dữ kiện. Và logout không được vỡ vì thiếu cookie."""
    mark = _max_id()
    assert client.post("/api/auth/logout").status_code == 200
    rows = [r for r in _events(mark) if r[2] == "logout"]
    assert rows, "mất luôn dòng vết khi không có cookie"


@requires_test_db
def test_logout_survives_a_malformed_cookie():
    """Cookie rác → decode ném → `_sub_of_token` nuốt → logout VẪN 200. Đường auth không bao giờ
    được vỡ vì chỗ ghi vết."""
    from app.config import AUTH_COOKIE

    r = client.post("/api/auth/logout", cookies={AUTH_COOKIE: "khong-phai-jwt.abc.xyz"})
    assert r.status_code == 200, f"cookie hỏng làm vỡ logout: {r.status_code}"
