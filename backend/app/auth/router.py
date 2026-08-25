"""Auth router — POST /api/auth/login (CONTRACT §1).

Router = tầng HTTP: nhận body, gọi service, set cookie JWT, trả resource trần / 401 envelope.
KHÔNG chứa business (service lo) — router chỉ dịch HTTP↔service.
"""

from __future__ import annotations

import re
import secrets
from urllib.parse import urlencode

import psycopg2
from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import RedirectResponse
from pydantic import BaseModel

from app import config
from app.auth import events as auth_events
from app.auth import google as google_oauth
from app.auth import otp as otp_service
from app.auth.deps import require_user
from app.auth.security import decode_token, make_token
from app.auth.service import UsernameTaken, authenticate, register
from app.config import AUTH_COOKIE, JWT_TTL_SECONDS
from app.errors import ApiError

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")  # format thô (demo-grade), không RFC đầy đủ

router = APIRouter(prefix="/api/auth", tags=["auth"])
# D-56: /api/me (Export FE T8-2) — router riêng prefix /api (không /api/auth). /api/auth/me GIỮ (FE cũ).
me_router = APIRouter(prefix="/api", tags=["me"])


class LoginBody(BaseModel):
    username: str
    password: str


class RegisterBody(BaseModel):
    username: str
    password: str
    email: str | None = None


class OtpRequestBody(BaseModel):
    email: str


class OtpVerifyBody(BaseModel):
    email: str
    code: str


def _set_auth_cookie(response: Response, token: str) -> None:
    """Set JWT httponly cookie — dùng chung login + register (EventSource dùng cookie, không header).
    secure=COOKIE_SECURE: prod https (=1) bật; dev http default off (landing merge — giữ google cookie flag)."""
    response.set_cookie(
        key=AUTH_COOKIE,
        value=token,
        httponly=True,
        samesite="lax",
        max_age=JWT_TTL_SECONDS,
        secure=config.COOKIE_SECURE,
    )


def _safe_auth_event(event: str, source: str, user_id: str | None) -> None:
    """LỚP CHẮN THỨ HAI cho vết auth — cùng khuôn `_record_shadow` (T24-3) và `_ring_doorbell`
    (T26-1).

    `events.record()` đã tự nuốt lỗi bên trong, nhưng nếu CHÍNH NÓ hỏng (bug trong hàm, import
    lỗi, chữ ký đổi) thì exception sẽ thoát thẳng vào đường auth và **giết đăng nhập**. Đó không
    phải giả thuyết: test `test_login_still_works_when_the_trail_is_broken` đã bắt đúng ca này —
    bản đầu của T29-2 thiếu lớp chắn này và login trả lỗi khi vết hỏng.

    Login là CỬA VÀO toàn hệ: không có lỗi nào của một cuốn sổ PHỤ được phép khoá nó."""
    try:
        auth_events.record(event, source, user_id)
    except Exception:  # noqa: BLE001 — cửa vào hệ > sổ vết, luôn luôn
        import logging

        logging.getLogger("auth.events").warning("auth_events: hook ghi vết lỗi — đăng nhập KHÔNG bị ảnh hưởng")


def _uid_of(result: dict) -> str | None:
    """`user_id` cho vết login mật khẩu.

    ⚠️ `authenticate()` trả `{token, user:{username, role}}` — **KHÔNG có id** trong payload, nên
    bản đầu của T29-2 moi theo khoá `id/user_id/sub` và luôn ra `None`: vết ghi được "có người
    đăng nhập" nhưng **không ghi được AI**, tức hụt đúng thứ cả cái bảng sinh ra để trả lời. Đo
    live mới lộ (`user=NULL`), test shape không bắt được vì nó chỉ assert "có dòng vết".

    Lấy từ `sub` của CHÍNH token vừa phát (`make_token(user_id=...)`) — không cần thêm truy vấn DB,
    và không đoán theo tên khoá. Giải mã lỗi → `None`: thiếu `user_id` vẫn hơn mất dòng vết, và
    TUYỆT ĐỐI không được ném lỗi ở đường auth."""
    return _sub_of_token(result.get("token"))


def _sub_of_token(token: str | None) -> str | None:
    """`sub` của MỘT JWT — dùng chung cho vết login (token vừa phát) và vết logout (cookie).

    Token vắng / decode lỗi → `None`. **TUYỆT ĐỐI không ném**: đây là đường auth, và cả hai chỗ gọi
    đều là ghi-vết best-effort — thiếu `user_id` vẫn hơn chặn cửa vào/ra hệ."""
    if not token:
        return None
    try:
        claims = decode_token(str(token))
    except Exception:  # noqa: BLE001 — đường auth: không bao giờ ném từ chỗ ghi vết
        return None
    sub = (claims or {}).get("sub")
    return str(sub) if sub else None


@router.post("/logout")
def logout(request: Request, response: Response) -> dict:
    """Log out — clear the httponly JWT cookie so reload does not re-auth.

    KHÔNG cần auth (gọi là xoá — idempotent). delete_cookie PHẢI khớp attributes lúc set (path/
    samesite/secure) — lệch thì browser GIỮ cookie (bug: khách thoát không thoát thật, máy chung).
    """
    response.delete_cookie(
        key=AUTH_COOKIE,
        path="/",
        samesite="lax",
        secure=config.COOKIE_SECURE,
        httponly=True,
    )
    # T30-2 (lật một phần D-166): logout KHÔNG ĐÒI auth, nhưng browser VẪN tự gửi cookie JWT kèm —
    # nên phần lớn ca hệ BIẾT ai đang thoát. D-166 bản đầu ghi thẳng NULL vì endpoint không nhận
    # `request`, tức **cơ chế biết được mà vết không dùng được** — đúng cái bẫy "có dòng vết ≠ dòng
    # vết dùng được" mà chính D-166 rút ra. Cookie vắng/decode lỗi → NULL vẫn HỢP LỆ (thoát khi
    # phiên đã hết hạn/đã xoá cookie): "có người bấm thoát lúc này" tự nó là dữ kiện.
    uid = _sub_of_token(request.cookies.get(AUTH_COOKIE))
    _safe_auth_event(auth_events.EVENT_LOGOUT, auth_events.SOURCE_LOGOUT, uid)
    return {"ok": True}


@router.post("/login")
def login(body: LoginBody, response: Response) -> dict:
    """Password login → {token, user} + httponly JWT cookie.

    {username, password} → {token, user:{username, role}} (CONTRACT §1).
    JWT cũng set vào cookie httponly (EventSource dùng cookie — không set header được)."""
    result = authenticate(body.username, body.password)
    if result is None:
        raise ApiError(
            status_code=401,
            code="unauthorized",
            message="Sai tên đăng nhập hoặc mật khẩu.",
            hint="Kiểm lại thông tin đăng nhập.",  # D-64: KHÔNG liệt kê account demo trên bề mặt public
            retryable=True,
        )
    _set_auth_cookie(response, result["token"])  # helper đã kèm secure=COOKIE_SECURE (google flag)
    # T29-2: vết vào/ra hệ — BEST-EFFORT, không bao giờ chặn login (xem app/auth/events.py LUẬT 1).
    _safe_auth_event(auth_events.EVENT_LOGIN, auth_events.SOURCE_PASSWORD, _uid_of(result))
    # Success = resource trần (CONTRACT §0) — trả token (FE dùng nếu cần) + user
    return result


# ── Google OAuth (persona KHÁCH D-56 — cửa phát JWT thêm; user/pass + DEV_SKIP_AUTH giữ nguyên) ──
# Flow Authorization-Code server-side (port pattern có sẵn): /google/start redirect Google (state
# cookie chống CSRF) → Google gọi /google/callback?code&state → đổi code → userinfo → upsert KHÁCH
# → set cookie JWT shb NHƯ login thường → 302 về FE. FE không cần trang callback (cookie theo host).

_STATE_COOKIE = "oauth_state"


@router.get("/providers")
def providers() -> dict:
    """Public auth-provider flags for FE boot (password + google bool; no secrets).

    Public — FE đọc lúc boot để render đúng nút login. Bool-only, không lộ key/client_id."""
    return {"password": True, "google": google_oauth.is_configured()}


@router.get("/google/start")
def google_start() -> RedirectResponse:
    """Start Google OAuth — redirect to account chooser (CSRF state in httponly cookie).

    Redirect sang màn chọn account Google. State ngẫu nhiên vào cookie httponly (chống CSRF)."""
    if not google_oauth.is_configured():
        raise ApiError(
            status_code=503,
            code="auth_provider_disabled",
            message="Đăng nhập Google chưa được bật trên server này.",
            hint="Đặt AUTH_GOOGLE_ENABLED=1 + GOOGLE_OAUTH_CLIENT_ID/SECRET trong env rồi restart.",
            retryable=False,
        )
    state = secrets.token_urlsafe(32)
    params = {
        "client_id": config.GOOGLE_OAUTH_CLIENT_ID,
        "redirect_uri": config.GOOGLE_OAUTH_REDIRECT_URI,
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "access_type": "online",
        "prompt": "select_account",
    }
    resp = RedirectResponse(f"{google_oauth.GOOGLE_AUTH_URL}?{urlencode(params)}")
    resp.set_cookie(_STATE_COOKIE, state, httponly=True, samesite="lax", max_age=600, secure=config.COOKIE_SECURE)
    return resp


@router.get("/google/callback")
def google_callback(request: Request, code: str | None = None, state: str | None = None) -> RedirectResponse:
    """Google OAuth callback — verify state, exchange code, upsert customer, set JWT cookie, redirect FE.

    Google gọi lại với ?code&state → verify state, đổi code, upsert KHÁCH, set cookie JWT, về FE."""
    if not google_oauth.is_configured():
        raise ApiError(
            status_code=503,
            code="auth_provider_disabled",
            message="Đăng nhập Google chưa được bật trên server này.",
            hint="Đặt AUTH_GOOGLE_ENABLED=1 + GOOGLE_OAUTH_CLIENT_ID/SECRET trong env rồi restart.",
            retryable=False,
        )
    if not code or not state:
        raise ApiError(
            status_code=400,
            code="oauth_malformed",
            message="Thiếu code hoặc state từ Google.",
            hint="Bắt đầu lại từ /api/auth/google/start.",
            retryable=True,
        )
    if request.cookies.get(_STATE_COOKIE) != state:
        raise ApiError(
            status_code=400,
            code="oauth_state_mismatch",
            message="State không khớp — có thể CSRF hoặc cookie hết hạn (10 phút).",
            hint="Bắt đầu lại từ /api/auth/google/start.",
            retryable=True,
        )
    try:
        access = google_oauth.exchange_code(code)
        info = google_oauth.fetch_userinfo(access)
    except google_oauth.GoogleOAuthError as e:
        raise ApiError(
            status_code=502,
            code="oauth_google_failed",
            message=f"Google từ chối phiên đăng nhập: {e}",
            hint="Thử lại; kéo dài → kiểm client_id/secret/redirect_uri khớp Google Console.",
            retryable=True,
        ) from e
    try:
        user = google_oauth.upsert_google_user(
            google_sub=info["sub"],
            email=info["email"],
            email_verified=bool(info.get("email_verified", False)),
        )
    except google_oauth.GoogleEmailConflict as e:
        raise ApiError(
            status_code=409,
            code="email_conflict",
            message="Email này đã có tài khoản khác (OTP/mật khẩu) và Google chưa xác minh email.",
            hint="Đăng nhập lại bằng OTP/mật khẩu bạn đã dùng trước đó, hoặc dùng email Google khác.",
            retryable=False,
        ) from e
    token = make_token(user_id=str(user["id"]), username=user["username"], role=user["role"])
    resp = RedirectResponse(config.FRONTEND_URL)
    resp.set_cookie(
        key=AUTH_COOKIE,
        value=token,
        httponly=True,
        samesite="lax",
        max_age=JWT_TTL_SECONDS,
        secure=config.COOKIE_SECURE,
    )
    resp.delete_cookie(_STATE_COOKIE)
    # T29-2b — vết đăng nhập đường Google. Đặt SAU khi cookie JWT đã set + state cookie đã dọn:
    # tới dòng này phiên coi như đã cấp xong, nên vết ghi đúng thứ ĐÃ xảy ra (đặt sớm hơn thì một
    # lỗi phía dưới sẽ để lại vết "đã đăng nhập" cho cú đăng nhập KHÔNG thành).
    # BEST-EFFORT như 3 đường kia: `_safe_auth_event` nuốt mọi lỗi — sổ vết hỏng KHÔNG được chặn
    # cửa vào hệ. KHÔNG đụng state/CSRF phía trên.
    _safe_auth_event(auth_events.EVENT_LOGIN, auth_events.SOURCE_GOOGLE, str(user["id"]))
    return resp


@router.post("/register", status_code=201)
def register_endpoint(body: RegisterBody, response: Response) -> dict:
    """Register a new customer → 201 {token, user}, auto-login (D-57).

    {username, password, email?} → 201 {token, user} (D-57 khách mới). Auto-login (set cookie).

    Validate (tầng HTTP): username 3-32 ký tự · password ≥4 (demo-grade) · email format thô nếu có.
    username trùng → 409 message CHUNG (không lộ user-nào-tồn-tại kiểu khác — defensive §3)."""
    username = (body.username or "").strip()
    if not (3 <= len(username) <= 32):
        raise ApiError(400, "bad_username", "Tên đăng nhập 3-32 ký tự.", "Chọn tên khác.", retryable=False)
    if len(body.password or "") < 4:
        raise ApiError(400, "bad_password", "Mật khẩu tối thiểu 4 ký tự.", "Chọn mật khẩu dài hơn.", retryable=False)
    if body.email and not _EMAIL_RE.match(body.email):
        raise ApiError(400, "bad_email", "Email không hợp lệ.", "Kiểm định dạng name@domain.", retryable=False)
    try:
        result = register(username, body.password, body.email)
    except UsernameTaken as e:
        raise ApiError(
            409, "username_taken", "Tên đăng nhập đã được dùng.", "Chọn tên đăng nhập khác.", retryable=False
        ) from e
    _set_auth_cookie(response, result["token"])
    return result


# ── OTP email (persona KHÁCH D-56/D-105 phong cách — S19 T19-2) ──────────────────────────────
# Cửa vào THÊM song song Google — /otp/request phát mã, /otp/verify xác minh → upsert customer +
# JWT cookie y hệt login. Account trong FIXED_OTP_ACCOUNTS (config, boot-refuse @example.test) đi
# TRỌN pipeline không cần SMTP — tester/demo dùng account ghim.


@router.post("/otp/request")
def otp_request(body: OtpRequestBody) -> dict:
    """Phát OTP qua email cho KHÁCH — {ok:true} LUÔN cho email ĐÚNG FORMAT (chống enumeration:
    không phân biệt email có/không có tài khoản — account tự tạo lúc verify OK, giống Google).

    Rate-limit / kênh-gửi lỗi VẪN lộ rõ mã lỗi riêng (không phải bí mật cần giấu như "email có
    tồn tại account hay không" — 2 khái niệm khác nhau)."""
    email = (body.email or "").strip().lower()
    if not _EMAIL_RE.match(email):
        raise ApiError(400, "bad_email", "Email không hợp lệ.", "Kiểm định dạng name@domain.", retryable=False)
    try:
        otp_service.issue(email)
    except otp_service.OtpRateLimited as e:
        raise ApiError(
            429,
            "otp_rate_limited",
            "Yêu cầu mã quá nhiều lần trong thời gian ngắn.",
            "Đợi ít phút rồi thử lại.",
            retryable=True,
        ) from e
    except otp_service.OtpChannelUnavailable as e:
        raise ApiError(
            503,
            "otp_channel_unavailable",
            "Kênh gửi mã (email) hiện chưa khả dụng.",
            _otp_unavailable_hint(),
            retryable=True,
        ) from e
    except psycopg2.Error as e:
        raise ApiError(500, "internal_error", "Lỗi hệ thống khi phát mã.", "Thử lại sau.", retryable=True) from e
    return {"ok": True}


def _otp_unavailable_hint() -> str:
    """Gợi ý khi kênh OTP chết — **KHÔNG mời người dùng đi vào con đường cũng đang chết**.

    Ca thật (blocker 25/8): server dựng THIẾU `FIXED_OTP_ACCOUNTS` → tài khoản ghim TẮT hết, mà
    hint vẫn bảo *"hoặc tài khoản demo (@example.test) nếu bạn là tester"*. Người vừa gõ đúng
    `admin-demo@example.test` — **đúng thứ hint bảo dùng** — rồi bị từ chối, nên họ đi tìm lỗi ở
    phía mình. Hint chỉ vào chính đường đang chết là hint TỆ HƠN không có hint: nó tiêu thời gian
    của người đọc vào một hướng đã biết trước là hỏng.

    Đọc `config.FIXED_OTP_ACCOUNTS` qua module attr (không cache) — cùng khuôn `otp.issue()`, để
    monkeypatch trong test ăn và để bật/tắt env đổi được hint mà không phải sửa chữ."""
    from app import config

    if config.FIXED_OTP_ACCOUNTS:
        return "Dùng đăng nhập Google, hoặc tài khoản demo (@example.test) nếu bạn là tester."
    return "Dùng đăng nhập Google. (Tài khoản demo @example.test hiện KHÔNG khả dụng trên máy chủ này.)"


@router.post("/otp/verify")
def otp_verify(body: OtpVerifyBody, response: Response) -> dict:
    """Xác minh OTP → {token, user} + JWT cookie y hệt login. Verify OK → upsert customer theo
    email (CÙNG KHUÔN Google — khách MỚI tự tạo, KHÔNG cần đăng ký trước).

    Sai/hết hạn/khoá/replay → CÙNG MỘT lỗi chung `otp_invalid` — không phân biệt lý do ra ngoài
    (service đã collapse — router KHÔNG được tái lộ bằng cách bọc khác nhau theo nhánh)."""
    email = (body.email or "").strip().lower()
    code = (body.code or "").strip()
    if not _EMAIL_RE.match(email) or not code:
        raise ApiError(400, "bad_request", "Thiếu email hoặc mã hợp lệ.", "Kiểm lại form.", retryable=False)
    try:
        ok = otp_service.verify(email, code)
    except psycopg2.Error as e:
        raise ApiError(500, "internal_error", "Lỗi hệ thống khi xác minh mã.", "Thử lại sau.", retryable=True) from e
    if not ok:
        raise ApiError(
            401,
            "otp_invalid",
            "Mã không đúng hoặc đã hết hạn.",
            "Kiểm lại mã hoặc bấm gửi lại mã mới.",
            retryable=True,
        )
    try:
        user = otp_service.upsert_otp_user(email)
    except psycopg2.Error as e:
        raise ApiError(500, "internal_error", "Lỗi hệ thống khi tạo tài khoản.", "Thử lại sau.", retryable=True) from e
    token = make_token(user_id=str(user["id"]), username=user["username"], role=user["role"])
    _set_auth_cookie(response, token)
    _safe_auth_event(auth_events.EVENT_LOGIN, auth_events.SOURCE_OTP, str(user["id"]))  # T29-2
    return {"token": token, "user": {"username": user["username"], "role": user["role"]}}


def _me_payload(claims: dict) -> dict:
    """D-56: {username, role, owner_id} phẳng (Export FE T8-2) + `user` wrap (FE boot-check cũ, không
    phá). owner_id của REQUESTER (JOIN users by claims.sub). DEV_SKIP_AUTH → admin owner_id=None."""
    owner_id = _owner_id_of(claims.get("sub"))
    username, role = claims.get("username"), claims.get("role")
    return {"username": username, "role": role, "owner_id": owner_id, "user": {"username": username, "role": role}}


@router.get("/me")
def me_auth(claims: dict = Depends(require_user)) -> dict:
    """Current user identity (username, role, owner_id) — legacy FE boot-check path.

    /api/auth/me — FE boot-check cũ. Giữ backward + thêm owner_id (D-56)."""
    return _me_payload(claims)


@me_router.get("/me")
def me(claims: dict = Depends(require_user)) -> dict:
    """Current user identity (username, role, owner_id) — canonical /api/me endpoint.

    /api/me (D-56 Export FE T8-2) — {username, role, owner_id}. Cùng payload /api/auth/me."""
    return _me_payload(claims)


def _owner_id_of(user_id: str | None) -> str | None:
    """owner_id của account (JOIN users by id). None = account ngân hàng (admin/user) hoặc không tồn tại."""
    if not user_id:
        return None
    import psycopg2

    from app.db.config import DATABASE_URL

    try:
        conn = psycopg2.connect(DATABASE_URL)
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT owner_id FROM users WHERE id::text=%s", (user_id,))
                row = cur.fetchone()
                return row[0] if row else None
        finally:
            conn.close()
    except psycopg2.Error:
        return None
