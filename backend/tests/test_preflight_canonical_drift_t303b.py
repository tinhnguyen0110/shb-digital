"""[BACKEND] T30-3b — mục preflight `so-script-vs-canonical` phải ĐỎ ĐƯỢC, không chỉ xanh.

Bối cảnh: `scripts/restart-server.sh` còn dựng **:8000** rất lâu sau khi canonical chuyển **:8888**
(D-74). Script vẫn "chạy được" nên không ai thấy — nhưng nó dựng **NHẦM CỬA**: người restart tin
server mới đã lên, thật ra đang đo tiến trình cũ. Đây là lớp lỗi *hệ tự nói sai về chính nó*, và
thứ duy nhất bắt được nó là một phép so **script ↔ nguồn sự thật (CLAUDE.md §1)**.

⚠️ Luật T28-10 (đồ-trang-trí): một check XANH không chứng minh gì — nó có thể xanh vì **không nhìn
thấy gì**. Nên test này bơm 4 kiểu drift GIẢ vào ĐÚNG hàm mà preflight đang gọi, đòi nó ĐỎ; và đòi
nó XANH trên file thật. Cùng khuôn đã dùng cho khoá LAB-sync (T29-4b) và thước card (T30-1).
"""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
_PF = REPO / "scripts" / "demo_preflight.py"


def _preflight():
    spec = importlib.util.spec_from_file_location("demo_preflight", _PF)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def pf():
    if not _PF.exists():
        pytest.skip("không có scripts/demo_preflight.py")
    return _preflight()


@pytest.fixture(scope="module")
def real() -> tuple[str, str]:
    return (
        (REPO / "CLAUDE.md").read_text(encoding="utf-8"),
        (REPO / "scripts" / "restart-server.sh").read_text(encoding="utf-8"),
    )


def test_real_files_match_canonical(pf, real):
    """Nhánh XANH trên file THẬT — nếu ai đổi canonical mà quên script (hoặc ngược lại), đỏ ở đây."""
    md, sh = real
    assert pf.canonical_drift(md, sh) == [], (
        "restart-server.sh KHÔNG còn khớp lệnh canonical CLAUDE.md §1 — sửa một trong hai, "
        "đừng bỏ qua: script lệch canonical là dựng nhầm cửa mà vẫn báo 'restart xong'."
    )


def test_catches_the_exact_drift_that_happened(pf, real):
    """**Hồi quy đích danh**: script :8000 trong khi canonical :8888 — bug có thật, sống nhiều tuần."""
    md, sh = real
    drift = pf.canonical_drift(md, sh.replace("PORT=8888", "PORT=8000"))
    assert any("PORT lệch" in d for d in drift), f"KHÔNG bắt được drift port — mục check vô dụng: {drift}"


def test_catches_missing_reload_flag(pf, real):
    md, sh = real
    drift = pf.canonical_drift(md, sh.replace('--port "$PORT" --reload', '--port "$PORT"'))
    assert any("--reload" in d for d in drift), f"thiếu --reload mà không bắt: {drift}"


def test_catches_reload_without_graceful_shutdown(pf, real):
    """D-74: `--reload` mà thiếu `--timeout-graceful-shutdown` → reload chờ SSE sống vô hạn, **wedge
    cả server** (đã xảy ra 2 lần ở S15). Đây là cặp đi liền, tách ra là hỏng."""
    md, sh = real
    drift = pf.canonical_drift(md, sh.replace("--reload --timeout-graceful-shutdown 5", "--reload"))
    assert any("graceful" in d for d in drift), f"reload-không-graceful mà không bắt: {drift}"


def test_says_so_when_canonical_itself_is_missing(pf, real):
    """Không tìm thấy canonical trong CLAUDE.md → phải NÓI RÕ, tuyệt đối không im lặng trả 'khớp'.
    Im lặng ở đây nghĩa là: xoá lệnh canonical khỏi CLAUDE.md thì check tự động xanh vĩnh viễn."""
    _, sh = real
    drift = pf.canonical_drift("tài liệu không có lệnh nào", sh)
    assert drift and "canonical" in drift[0], f"mất canonical mà vẫn báo khớp: {drift}"


def test_check_is_wired_into_preflight_main(pf):
    """Hàm đúng mà KHÔNG được gọi thì bảng preflight vẫn xanh — đúng cái bẫy `check_fixed_otp_env`
    đã dính (viết xong, quên nối vào `main()`, phát hiện nhờ đếm SỐ MỤC chứ không nhờ chữ PASS)."""
    src = _PF.read_text(encoding="utf-8")
    body = src[src.index("def main() -> int:"):]
    assert "check_script_vs_canonical," in body, "mục mới CHƯA được nối vào main() — bảng sẽ không chạy nó"


# ── URL mặc định phải khớp canonical (T30-3c — tester bắt qua tower_url của chuông cửa) ─────────
# `tower_url` trong payload chuông trỏ `http://localhost:5173/tower/...`: sai CẢ port (5173 ≠ 5555
# canonical) LẪN host (`localhost` ≠ `127.0.0.1`, D-151 — vite bind IPv4-only). Không chặn giao dịch,
# nhưng hỏng ĐÚNG tính năng chuông sinh ra để làm: bấm-link-đi-duyệt.
# Port kỳ vọng DERIVE từ CLAUDE.md §1, KHÔNG gõ cứng — gõ cứng thì chính test này thành chỗ drift kế.


def _canonical_fe_port() -> str:
    md = (REPO / "CLAUDE.md").read_text(encoding="utf-8")
    m = re.search(r"npm run dev -- --port (\d+) --strictPort", md)
    assert m, "không tìm thấy lệnh chạy FE canonical trong CLAUDE.md §1"
    return m.group(1)


@pytest.mark.parametrize("getter", ["app_url", "frontend_url"])
def test_default_urls_match_canonical_fe(monkeypatch, getter):
    """Default (khi KHÔNG set env) phải trỏ FE canonical `127.0.0.1:<port CLAUDE.md>`."""
    monkeypatch.delenv("APP_URL", raising=False)
    monkeypatch.delenv("FRONTEND_URL", raising=False)
    port = _canonical_fe_port()

    if getter == "app_url":
        import importlib

        import app.notify.hooks as hooks

        importlib.reload(hooks)
        url = hooks.app_url()
    else:
        import importlib

        import app.config as cfg

        importlib.reload(cfg)
        url = cfg.FRONTEND_URL

    assert f":{port}" in url, f"{getter} default lệch port canonical :{port} → {url}"
    assert "localhost" not in url, (
        f"{getter} default dùng `localhost` — D-151: dùng 127.0.0.1 (vite bind IPv4-only) → {url}"
    )
