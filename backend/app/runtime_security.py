"""runtime_security — boot-check cấu hình NGUY HIỂM, raise LÚC IMPORT (khuôn D-100).

VÌ SAO RAISE CHỨ KHÔNG WARNING (D-100, học từ sự cố THẬT repo AIConnect): warning thì server VẪN
BOOT, cấu hình nguy hiểm sống tiếp và không ai đọc log — `FIXED_OTP_EMAIL` không gate domain từng
bị set bằng Gmail thật của owner, thành backdoor người thật mà server chạy bình thường. Nên ở đây:
sai cấu hình ⇒ **`app.main` không import được ⇒ uvicorn KHÔNG lên**. Không có cửa "chạy tạm rồi
sửa sau".

── NGUYÊN TẮC: CHỈ SIẾT KHI CHẠY THẬT ─────────────────────────────────────────────────────────
Mặc định `SHB_RUNTIME_MODE` = `dev` → **KHÔNG check gì**, dev/demo/CI chạy y như trước (creds
`shb/shb`, JWT default, provider gì cũng được). Chỉ khi vận hành CỐ Ý khai `SHB_RUNTIME_MODE=bank`
(ý: "đây là môi trường ngân hàng thật") thì 4 cửa dưới mới đóng lại. Lý do chọn opt-in: bật mặc
định sẽ chặn chính máy dev của đội ngay lần chạy kế, và cái giá của false-positive ở boot-check là
cả team đứng hình — còn giá trị thật của nó chỉ xuất hiện ở môi trường thật.

`SHB_RUNTIME_MODE` giá trị lạ (không phải `dev`/`bank`) → **raise** (fail-closed): gõ sai
`SHB_RUNTIME_MODE=bnak` mà im lặng chạy chế độ dev ở môi trường thật là đúng lớp lỗi module này
sinh ra để chặn — im lặng hạ mức an toàn.

── 4 CỬA (chỉ áp ở mode `bank`) ───────────────────────────────────────────────────────────────
① JWT secret: cấm giá trị DEMO/DEFAULT (`app.config.JWT_SECRET` mặc định) + cấm secret quá ngắn.
② DB creds: cấm user/password mặc định `shb/shb` trong `DATABASE_URL`.
③ Provider: mọi provider đang BẬT phải nằm trong allowlist `SHB_BANK_PROVIDER_ALLOWLIST`.
④ Embed CORS (T24-5): `SHB_EMBED_ORIGINS` (đọc qua `app.config.EMBED_ORIGINS`) cấm chứa `'*'`
   (hệ dùng cookie auth — `allow_credentials=True` + `'*'` là lỗ hổng CORS kinh điển) và cấm origin
   `http://` không phải localhost/127.0.0.1 (bank = production, http trần rò cookie qua mạng).
   RỖNG vẫn đạt (embed không dùng ở deploy đó — 0 middleware gắn, cửa này không có gì để canh).

MESSAGE LUÔN NÓI RÕ THIẾU GÌ + SỬA THẾ NÀO, và **KHÔNG BAO GIỜ in giá trị bí mật** (không in
secret, không in password, không in base_url) — cùng kỷ luật `Providers.public_view()`: người đọc
log/màn hình lỗi không được nhặt được credential từ chính thông báo lỗi.
"""

from __future__ import annotations

import os
from urllib.parse import urlsplit

_MODE_ENV = "SHB_RUNTIME_MODE"
_DEV = "dev"
_BANK = "bank"
_VALID_MODES = (_DEV, _BANK)

# Độ dài tối thiểu cho JWT secret ở mode bank. 32 ký tự ≈ 256-bit khi sinh bằng `openssl rand -hex 16`
# trở lên — đủ cho HS256 (JWT_ALG hiện hành). Không phải con số thần thánh, là sàn chống secret gõ tay.
_MIN_JWT_SECRET_LEN = 32

# Creds mặc định của môi trường dev (CLAUDE.md §1: `postgresql://shb:shb@localhost:5432/shb`).
_DEFAULT_DB_USER = "shb"
_DEFAULT_DB_PASSWORD = "shb"

_ALLOWLIST_ENV = "SHB_BANK_PROVIDER_ALLOWLIST"

# Cửa ④ — cùng env FE T24-4 dùng để nhúng widget (app/config.EMBED_ORIGINS đọc CÙNG biến này,
# 1 nguồn sự thật — không gõ tên env 2 nơi rồi lệch).
_EMBED_ORIGINS_ENV = "SHB_EMBED_ORIGINS"
_LOCAL_HOSTS = {"localhost", "127.0.0.1"}


class RuntimeSecurityError(RuntimeError):
    """Cấu hình nguy hiểm ở `SHB_RUNTIME_MODE=bank` — raise lúc import → server KHÔNG boot.
    Message luôn nêu: sai CÁI GÌ + SỬA THẾ NÀO, và KHÔNG chứa giá trị bí mật."""


def runtime_mode(env: dict[str, str] | None = None) -> str:
    """`dev` (mặc định) | `bank`. Giá trị lạ → raise (fail-closed — xem docstring module).
    `env` tiêm được để test không phải đụng `os.environ` thật."""
    src = os.environ if env is None else env
    raw = (src.get(_MODE_ENV) or _DEV).strip().lower()
    if raw not in _VALID_MODES:
        raise RuntimeSecurityError(
            f"{_MODE_ENV}='{raw}' không hợp lệ — chỉ nhận {' | '.join(_VALID_MODES)}. "
            f"Gõ sai tên mode mà vẫn chạy tiếp nghĩa là âm thầm hạ mức an toàn, nên server dừng ở đây. "
            f"Sửa env {_MODE_ENV} rồi khởi động lại (bỏ trống = '{_DEV}')."
        )
    return raw


def _check_jwt_secret(secret: str) -> list[str]:
    """[] = đạt. Cấm secret DEMO/DEFAULT và secret quá ngắn. KHÔNG in giá trị secret ra message."""
    from app.config import _DEFAULT_JWT_SECRET

    problems: list[str] = []
    if secret == _DEFAULT_JWT_SECRET:
        problems.append(
            "JWT_SECRET đang là GIÁ TRỊ MẶC ĐỊNH của repo (ai đọc source cũng biết → ký được token "
            "admin giả). Sinh secret riêng: `openssl rand -hex 32`, đặt vào env JWT_SECRET."
        )
    elif len(secret) < _MIN_JWT_SECRET_LEN:
        problems.append(
            f"JWT_SECRET quá ngắn ({len(secret)} ký tự, cần ≥ {_MIN_JWT_SECRET_LEN}). Sinh bằng `openssl rand -hex 32`."
        )
    return problems


def _check_db_creds(database_url: str) -> list[str]:
    """[] = đạt. Cấm user/password mặc định `shb/shb`. KHÔNG in password (kể cả sai) ra message."""
    problems: list[str] = []
    try:
        parts = urlsplit(database_url)
    except ValueError:
        return ["DATABASE_URL không parse được — kiểm lại định dạng `postgresql://user:pass@host:port/db`."]
    if parts.username == _DEFAULT_DB_USER and parts.password == _DEFAULT_DB_PASSWORD:
        problems.append(
            f"DATABASE_URL đang dùng creds MẶC ĐỊNH của môi trường dev (user '{_DEFAULT_DB_USER}'/"
            "password mặc định). Tạo user riêng có mật khẩu thật rồi đặt lại DATABASE_URL."
        )
    return problems


def _check_providers(enabled: list[str], allowlist_raw: str) -> list[str]:
    """[] = đạt. MỌI provider đang bật phải ∈ allowlist. Allowlist RỖNG → raise (fail-closed:
    ở mode bank mà không ai khai được phép chạy provider nào thì KHÔNG chạy provider nào)."""
    allow = {p.strip() for p in (allowlist_raw or "").split(",") if p.strip()}
    if not allow:
        return [
            f"{_ALLOWLIST_ENV} chưa khai. Ở mode '{_BANK}' phải liệt kê TƯỜNG MINH provider được "
            f"phép (vd {_ALLOWLIST_ENV}='m1'). Bỏ trống = không provider nào được duyệt, nên server dừng."
        ]
    outside = sorted(p for p in enabled if p not in allow)
    if outside:
        return [
            f"Provider đang BẬT nhưng KHÔNG có trong {_ALLOWLIST_ENV}: {outside}. "
            f"Hoặc thêm vào allowlist (nếu đúng là provider ngân hàng duyệt), hoặc tắt qua "
            "SHB_PROVIDERS_DISABLED. Không tự nới ở đây."
        ]
    return []


def _check_embed_origins(raw: str) -> list[str]:
    """[] = đạt. RỖNG = đạt (tính năng chưa dùng ở deploy này — không có gì để canh).

    Cấm `'*'`: `allow_credentials=True` + `'*'` KHÔNG bị browser chặn như người ta hay tưởng —
    Starlette không gửi `*`, nó ECHO nguyên văn Origin người gọi kèm `allow-credentials: true`
    (đo thật, xem khối comment `app/config.py::_parse_embed_origins`), tức mọi website đọc được
    API bằng cookie phiên của khách. `app.config` đã LOẠI `'*'` từ tầng parse ở MỌI mode nên
    thực tế nó không tới được middleware; cửa này giữ lại để **báo cấu hình SAI ngay lúc boot** ở
    mode bank thay vì im lặng bỏ qua — người khai `'*'` cần biết mình khai sai, không phải tự hỏi
    sao embed không chạy.

    Cấm origin `http://` không phải localhost/127.0.0.1 — sản xuất phải https, http trần rò
    cookie qua mạng. (Đây là phần cửa ④ làm việc THẬT: `app.config` không lọc http.)"""
    origins = [o.strip() for o in (raw or "").split(",") if o.strip()]
    problems: list[str] = []
    if "*" in origins:
        problems.append(
            f"{_EMBED_ORIGINS_ENV} chứa '*' — CẤM ở mode bank (hệ dùng cookie auth, "
            "allow_credentials=True + '*' là lỗ hổng CORS kinh điển). Liệt kê tường minh từng "
            "domain host trang nhúng widget, phẩy-ngăn-cách."
        )
    bad_http = sorted(
        o for o in origins if o != "*" and urlsplit(o).scheme == "http" and urlsplit(o).hostname not in _LOCAL_HOSTS
    )
    if bad_http:
        problems.append(
            f"{_EMBED_ORIGINS_ENV} chứa origin http:// KHÔNG phải localhost/127.0.0.1: {bad_http} — "
            "ở mode bank phải https:// (http trần rò cookie phiên qua mạng). Sửa origin sang https, "
            "hoặc bỏ khỏi danh sách nếu domain đó chưa có TLS."
        )
    return problems


def _enabled_provider_names() -> list[str]:
    """Tên provider đang BẬT — đọc qua `providers.public_view()` (đã loại disabled + KHÔNG kèm
    key/base_url). Dùng chính singleton mà API `/models` dùng: 1 nguồn sự thật, và không mở đường
    đọc secret ở đây.

    ⚠️ `import` để NGOÀI try (chỉ bọc `public_view()`): tên symbol sai là LỖI CODE, phải nổ ngay —
    bọc cả import thì `ImportError` bị nuốt, hàm trả `[]` VĨNH VIỄN và cửa ③ **không bao giờ bắt
    được provider lạ** mà không ai hay (fail-closed đội lốt hoạt-động-bình-thường). Đây là lỗi
    THẬT bản đầu tao viết — gõ `PROVIDERS` trong khi singleton tên `providers`, test đỏ mới lộ.
    `test_enabled_provider_names_reads_real_registry` khoá vĩnh viễn chuyện đó.
    Còn `public_view()` ném (yaml hỏng lúc chạy) là điều kiện RUNTIME → nuốt, coi như 0 provider;
    cửa ③ vẫn đòi allowlist nên vẫn fail-closed đúng hướng."""
    from app.orch.providers import providers

    try:
        return [p["name"] for p in providers.public_view()]
    except Exception:  # noqa: BLE001 — registry lỗi runtime KHÔNG được làm sập boot-check
        return []


def enforce(env: dict[str, str] | None = None) -> str:
    """Chạy 4 cửa theo mode. Trả mode đã áp dụng. Raise `RuntimeSecurityError` gom TẤT CẢ vấn đề
    trong MỘT message (không bắt người vận hành sửa 1 lỗi → chạy lại → gặp lỗi kế; ở boot-check
    mỗi vòng thử là 1 lần deploy)."""
    src = os.environ if env is None else env
    mode = runtime_mode(src)
    if mode != _BANK:
        return mode

    from app.config import EMBED_ORIGINS, JWT_SECRET
    from app.db.config import DATABASE_URL

    problems: list[str] = []
    problems += _check_jwt_secret(src.get("JWT_SECRET", JWT_SECRET))
    problems += _check_db_creds(src.get("DATABASE_URL", DATABASE_URL))
    problems += _check_providers(_enabled_provider_names(), src.get(_ALLOWLIST_ENV, ""))
    problems += _check_embed_origins(src.get(_EMBED_ORIGINS_ENV, ",".join(EMBED_ORIGINS)))

    if problems:
        bullets = "\n".join(f"  {i}. {p}" for i, p in enumerate(problems, 1))
        raise RuntimeSecurityError(
            f"{_MODE_ENV}={_BANK} nhưng cấu hình CHƯA đạt mức chạy thật — server KHÔNG boot.\n"
            f"{bullets}\n"
            f"(Đang chạy lab/demo? Bỏ {_MODE_ENV} hoặc đặt = '{_DEV}'.)"
        )
    return mode
