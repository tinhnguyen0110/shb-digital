"""[BACKEND] T24-5 — CORS cho đường NHÚNG (`SHB_EMBED_ORIGINS`) + cửa ④ của `runtime_security`.

Code T24-5 đã có sẵn trên đĩa; file này bù phần TEST còn thiếu (Gate 2 hở ở một tính năng chạm
auth-bằng-cookie).

**Vì sao phải reload module, không dựng app giả:** `EMBED_ORIGINS` đọc env lúc IMPORT
`app.config`, và `app/main.py` quyết gắn/không gắn `CORSMiddleware` lúc import chính nó. Dựng một
FastAPI mini rồi tự `add_middleware` trong test là **test bản sao của mình, không phải dây thật** —
đúng loại test tự-xác-nhận CLAUDE.md §6a cấm. Nên `_app_with_origins()` reload đúng 2 module thật
rồi TRẢ NGUYÊN TRẠNG (kèm assert trạng thái đã về sạch — module toàn cục mà rò sang test sau thì
hỏng theo thứ tự, rất khó truy).
"""

from __future__ import annotations

import importlib
import sys
from contextlib import contextmanager

import pytest
from fastapi.testclient import TestClient

import app.config as app_config
import app.main as app_main
import app.runtime_security as rs

ALLOWED = "https://host-a.example.com"
OTHER = "https://ke-la.example.com"


# Chốt IDENTITY để tự canh chính mình (xem `_app_with_origins`). `FixedOtpConfigError` là ca THẬT
# đã nổ: `test_otp_t19_2.py` giữ class này từ lúc import, `pytest.raises(FixedOtpConfigError)` so
# bằng IDENTITY — reload `app.config` sinh class MỚI thì mọi `raises` bên đó trượt sạch.
_CONFIG_MODULE = app_config
_CONFIG_CLASS = app_config.FixedOtpConfigError


@contextmanager
def _app_with_origins(monkeypatch: pytest.MonkeyPatch, raw: str):
    """Dựng app THẬT với `EMBED_ORIGINS` = `raw` đã parse, rồi trả nguyên trạng.

    ⚠️ **TUYỆT ĐỐI KHÔNG `importlib.reload(app.config)`** — bản đầu của file này làm vậy và **đánh
    trượt 4 test `test_otp_t19_2.py`** (tester bắt được, 3/3 run): reload thay TOÀN BỘ object trong
    module, kể cả các CLASS. `app/config.py` định nghĩa `FixedOtpConfigError`; `test_otp` đã
    `from app.config import FixedOtpConfigError` từ lúc import và giữ class CŨ, trong khi
    `config.py` sau reload raise class MỚI → `pytest.raises` so identity nên trượt hết. Guard cũ
    của file này soi GIÁ TRỊ (`EMBED_ORIGINS == []`) nên mù hoàn toàn trước loại hỏng này —
    **giá trị đúng mà identity đã đổi**.

    Cách làm hiện tại tách đúng 2 mắt xích, mỗi mắt xích một kiểu test:
      · env → list  : `_parse_embed_origins` (test thuần, không đụng module nào)
      · list → app  : patch GIÁ TRỊ `EMBED_ORIGINS` trên module CÓ SẴN (identity nguyên vẹn) rồi
                      reload DUY NHẤT `app.main` để nó chạy lại đúng nhánh `if EMBED_ORIGINS:` lúc
                      import — vẫn là hành-vi-import-thật, không phải app tự dựng bản sao.
    Reload `app.main` an toàn theo cách config không an toàn: `main.py` KHÔNG định nghĩa class nào,
    16 file test giữ `from app.main import app` chỉ giữ một instance FastAPI đã dựng xong và vẫn
    chạy bình thường."""
    original = app_config.EMBED_ORIGINS
    monkeypatch.setattr(app_config, "EMBED_ORIGINS", app_config._parse_embed_origins(raw))
    reloaded = importlib.reload(app_main)
    try:
        yield reloaded.app
    finally:
        # trả GIÁ TRỊ trước, rồi dựng lại app sạch — không để app còn middleware rò sang test sau
        monkeypatch.setattr(app_config, "EMBED_ORIGINS", original)
        importlib.reload(app_main)
        # guard cũ (giá trị) + guard MỚI (identity) — cái thứ hai mới bắt được bug đã xảy ra
        assert app_config.EMBED_ORIGINS == original, "khôi phục hỏng — EMBED_ORIGINS rò sang test sau"
        assert sys.modules["app.config"] is _CONFIG_MODULE, "app.config bị thay module — sẽ phá test khác"
        assert app_config.FixedOtpConfigError is _CONFIG_CLASS, (
            "class trong app.config đổi IDENTITY — mọi pytest.raises giữ class cũ sẽ trượt (ca test_otp)"
        )
        assert not _has_cors(app_main.app), "app toàn cục còn dính CORSMiddleware sau khi test xong"


def _has_cors(app) -> bool:
    return any("CORSMiddleware" in str(m.cls) for m in app.user_middleware)


# ── (1) parse env — thuần hàm ──────────────────────────────────────────────────────────────────


def test_parse_embed_origins_strips_and_drops_empty():
    assert app_config._parse_embed_origins("") == []
    assert app_config._parse_embed_origins("  ") == []
    assert app_config._parse_embed_origins(f" {ALLOWED} , {OTHER} ,") == [ALLOWED, OTHER]


def test_parse_drops_wildcard_in_every_mode():
    """`'*'` bị loại NGAY TẦNG PARSE, không đợi cửa ④ (chỉ chạy mode bank, mà mặc định là dev)."""
    assert app_config._parse_embed_origins("*") == []
    assert app_config._parse_embed_origins(f"*,{ALLOWED}") == [ALLOWED]


def test_wildcard_alone_attaches_no_middleware(monkeypatch):
    """Khai mỗi `'*'` → list rỗng → KHÔNG gắn middleware → embed HỎNG TO (thấy ngay), thay vì mở
    toang lặng lẽ. Hướng fail đúng: một tính năng chết ồn ào hơn một lỗ hổng im lặng."""
    with _app_with_origins(monkeypatch, "*") as app:
        assert not _has_cors(app)
        r = TestClient(app).get("/api/health", headers={"Origin": OTHER})
        assert "access-control-allow-origin" not in {k.lower() for k in r.headers}


def test_wildcard_mixed_does_not_open_door_to_everyone(monkeypatch):
    """**Ca đắt nhất — lỗ thật, đo được, của bản T24-5 chưa review.**

    Starlette `allow_origins=["*"] + allow_credentials=True` KHÔNG gửi `*`: nó ECHO nguyên văn
    Origin người gọi kèm `allow-credentials: true`. Đo trực tiếp trên Starlette:
        A-C-A-O = https://ke-hoan-toan-la.example.com  ·  A-C-A-Cred = true
    Nghĩa là browser KHÔNG cứu, và mọi website gọi được API bằng cookie phiên của khách. Cửa ④
    chỉ chạy mode bank, còn mặc định là dev — máy demo chạy dev. Sau khi loại `'*'` ở tầng parse,
    origin lạ PHẢI không được echo lại nữa."""
    with _app_with_origins(monkeypatch, f"*,{ALLOWED}") as app:
        assert app_config.EMBED_ORIGINS == [ALLOWED], "'*' vẫn lọt vào allow_origins"
        client = TestClient(app)
        good = client.get("/api/health", headers={"Origin": ALLOWED})
        assert good.headers.get("access-control-allow-origin") == ALLOWED
        evil = client.get("/api/health", headers={"Origin": OTHER})
        assert evil.headers.get("access-control-allow-origin") not in (OTHER, "*"), (
            "origin lạ vẫn được echo — cookie phiên khách đọc được từ website bất kỳ"
        )


# ── (2) env RỖNG = KHÔNG gắn middleware (mặc định 0 đổi hành vi) ───────────────────────────────


def test_empty_env_attaches_no_cors_and_emits_no_header(monkeypatch):
    """Mặc định phải là KHÔNG có CORS: deploy chưa dùng embed không được đổi hành vi một tí nào."""
    with _app_with_origins(monkeypatch, "") as app:
        assert not _has_cors(app), "env rỗng mà vẫn gắn CORSMiddleware"
        r = TestClient(app).get("/api/health", headers={"Origin": ALLOWED})
        assert r.status_code == 200
        assert "access-control-allow-origin" not in {k.lower() for k in r.headers}


# ── (3) env CÓ origin — trong list vs ngoài list ───────────────────────────────────────────────


def test_preflight_allowed_origin_gets_credentials_headers(monkeypatch):
    with _app_with_origins(monkeypatch, ALLOWED) as app:
        assert _has_cors(app)
        r = TestClient(app).options(
            "/api/health",
            headers={
                "Origin": ALLOWED,
                "Access-Control-Request-Method": "GET",
                "Access-Control-Request-Headers": "authorization,content-type",
            },
        )
        assert r.status_code in (200, 204), r.text
        assert r.headers.get("access-control-allow-origin") == ALLOWED
        # cookie auth (D-56) → credentials PHẢI bật, và khi bật thì origin không bao giờ được là '*'
        assert r.headers.get("access-control-allow-credentials") == "true"
        assert r.headers.get("access-control-allow-origin") != "*"
        allow_headers = (r.headers.get("access-control-allow-headers") or "").lower()
        assert "authorization" in allow_headers and "content-type" in allow_headers


def test_preflight_foreign_origin_is_not_allowed(monkeypatch):
    """Origin NGOÀI allowlist: tuyệt đối không được nhận lại A-C-A-O của chính nó."""
    with _app_with_origins(monkeypatch, ALLOWED) as app:
        r = TestClient(app).options(
            "/api/health",
            headers={"Origin": OTHER, "Access-Control-Request-Method": "GET"},
        )
        assert r.headers.get("access-control-allow-origin") not in (OTHER, "*")


def test_simple_get_echoes_only_allowed_origin(monkeypatch):
    with _app_with_origins(monkeypatch, ALLOWED) as app:
        client = TestClient(app)
        ok = client.get("/api/health", headers={"Origin": ALLOWED})
        assert ok.headers.get("access-control-allow-origin") == ALLOWED
        bad = client.get("/api/health", headers={"Origin": OTHER})
        assert bad.status_code == 200, "CORS là phanh của BROWSER — server vẫn trả 200, đúng thiết kế"
        assert bad.headers.get("access-control-allow-origin") not in (OTHER, "*"), (
            "server echo lại origin lạ = allowlist vô nghĩa"
        )


# ── (4) cửa ④ runtime_security — HAI CHIỀU ────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "raw",
    [
        "",  # chưa dùng tính năng → không có gì để canh
        ALLOWED,
        "http://localhost:5555",  # http nội bộ vẫn cho (dev host nhúng thử)
        "http://127.0.0.1:8888",
    ],
)
def test_gate4_passes_clean_config(raw):
    assert rs._check_embed_origins(raw) == [], raw


def test_gate4_blocks_wildcard():
    """`'*'` + `allow_credentials=True` là lỗ hổng CORS kinh điển. Browser thực ra tự chặn tổ hợp
    này — nhưng khai '*' vẫn là cấu hình SAI Ý ĐỊNH, phải chặn từ gốc chứ không đợi browser cứu."""
    problems = rs._check_embed_origins("*")
    assert len(problems) == 1 and "CẤM ở mode bank" in problems[0]


def test_gate4_blocks_plain_http_origin_but_not_localhost():
    problems = rs._check_embed_origins(f"http://tren-mang.example.com,{ALLOWED},http://localhost:3000")
    assert len(problems) == 1
    assert "tren-mang.example.com" in problems[0]
    # Soát ĐÚNG origin bị nêu tên, KHÔNG soát chữ "localhost" chung chung: câu thông báo có sẵn
    # cụm "KHÔNG phải localhost/127.0.0.1", nên `"localhost" not in msg` luôn fail dù code đúng
    # (bản đầu của test này fail vì vậy — check sai, không phải code sai).
    assert "http://localhost:3000" not in problems[0], "localhost bị gộp nhầm vào danh sách xấu"
    assert ALLOWED not in problems[0], "origin https hợp lệ bị gộp nhầm vào danh sách xấu"


def test_gate4_reports_both_problems_at_once():
    """Gom HẾT lỗi trong MỘT thông báo — người sửa config không phải boot lại 2 lần để phát hiện
    lỗi thứ hai (cùng khuôn 3 cửa có sẵn của `runtime_security`)."""
    assert len(rs._check_embed_origins("*,http://tren-mang.example.com")) == 2
