#!/usr/bin/env python3
"""demo_preflight.py (T27-4) — checklist A của `handoff/07-runbook-demo.md` thành MỘT LỆNH.

    uv run --directory backend python ../scripts/demo_preflight.py

Ngày diễn, người cầm máy chạy 1 lệnh là biết ngay còn thiếu gì — **không cần hiểu hệ**. Mỗi mục
in một trong ba trạng thái:

    PASS    máy kiểm được và ĐẠT
    FAIL    máy kiểm được và HỎNG → có dòng "→ làm gì" ngay dưới, chép-dán được
    MANUAL  máy KHÔNG kiểm được (cần mắt người / cần thao tác ngoài) → in điều phải tự soát

⚠️ **KHÔNG ghi DB (chỉ `SELECT`), không restart gì, không sửa mã nguồn.** Nhưng **KHÔNG còn
"thuần đọc" tuyệt đối** — có ĐÚNG 2 ngoại lệ, khai ở đây thay vì để chữ "thuần đọc" hứa quá
(bài học T28-4b: tính từ tuyệt đối là chỗ cần đo trước khi ship):
  1. chạy 3 file test khoá LAB (pytest);
  2. chạy `npm run build` của FE — **việc này GHI `frontend/dist/` + `tsbuildinfo`**. Chấp nhận vì
     đó là output build tái tạo được, không phải mã nguồn/dữ liệu; và vì lớp lỗi nó bắt chỉ hiện
     ra lúc bundle (xem `check_frontend_build`).

⚠️ **ĐÍNH CHÍNH (đo được, 25/8):** 3 file lock đó **CÓ đụng DB** — `test_hotfix_f2_f3.py` và
`test_products_ops_port_t123.py` mang `requires_db`. Kế hoạch T27-4 (và cả tao lúc viết bản đầu)
tưởng chúng thuần-đọc-mã-nguồn. Hệ quả THẬT: DB hỏng → 3 test **skip** → chỉ còn `14 passed`, và
bản đầu của script báo *"số test đã đổi"* — tức chỉ người đọc đi săn một cú lệch LAB KHÔNG TỒN
TẠI, đúng lúc họ đang cuống trước giờ diễn. Nay phân biệt rõ: có `skipped` → nói thẳng là do DB.

⚠️ **Exit code chỉ tính mục MÁY KIỂM ĐƯỢC.** MANUAL không bao giờ làm đỏ exit code — nếu không
sẽ thành cái đèn đỏ vĩnh viễn, và một đèn đỏ luôn đỏ thì người ta học cách phớt lờ nó, kể cả lúc
nó đỏ thật. Đổi lại, MANUAL được in RÕ ở cuối để người còn phải tự trả lời.
"""

from __future__ import annotations

import json
import os
import re
import socket
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
BACKEND = REPO / "backend"
BE_URL = "http://127.0.0.1:8888"  # 127.0.0.1 chứ không localhost (D-151)
FE_PORT = 5555
HF_MODEL_DIR = "models--bkai-foundation-models--vietnamese-bi-encoder"
LOCK_FILES = (  # nguồn: handoff/01-trang-thai-hien-tai.md (số 20 cũ đã stale)
    "tests/test_hotfix_f2_f3.py",
    "tests/test_products_ops_port_t123.py",
    "tests/test_lab_sync_lock_legal_retrieval.py",
)
# NGƯỠNG SÀN, không phải đẳng thức (team-lead duyệt 25/8): rủi ro cần canh là ai đó XOÁ khoá —
# sàn bắt được. Đẳng thức thì kêu cả khi THÊM khoá hợp lệ → treadmill: T29-4b thêm 12 test khoá
# làm mục này đỏ suốt nửa ngày mà không ai thấy (preflight KHÔNG nằm trong suite → chỉ đỏ khi
# có người bấm). Số dưới là SÀN hiện tại; tụt xuống dưới = có khoá bị gỡ, phải soát.
LOCK_EXPECTED = 29
POLICY_KNOBS = ("auto_approve_min_vnd", "auto_approve_max_vnd", "tier2_auto_enabled")

PASS, FAIL, MANUAL = "PASS", "FAIL", "MANUAL"
_ICON = {PASS: "✅", FAIL: "❌", MANUAL: "👁 "}
results: list[tuple[str, str, str, str]] = []  # (status, tên mục, chi tiết, làm gì)


def record(status: str, name: str, detail: str, fix: str = "") -> None:
    results.append((status, name, detail, fix))


def _get(path: str, timeout: float = 4.0) -> tuple[int, dict | None]:
    try:
        with urllib.request.urlopen(f"{BE_URL}{path}", timeout=timeout) as r:  # noqa: S310 — host cố định
            body = r.read().decode()
            try:
                return int(r.status), json.loads(body)
            except json.JSONDecodeError:
                return int(r.status), None
    except (urllib.error.URLError, TimeoutError, OSError):
        return 0, None


def _port_open(port: int) -> bool:
    with socket.socket() as s:
        s.settimeout(1.0)
        return s.connect_ex(("127.0.0.1", port)) == 0


def _pg(sql: str) -> list[tuple] | None:
    """SELECT-only. `None` = không kết nối/không truy vấn được (KHÔNG phải 'rỗng')."""
    try:
        import psycopg2
    except ImportError:
        return None
    url = os.environ.get("DATABASE_URL", "postgresql://shb:shb@localhost:5432/shb")
    try:
        conn = psycopg2.connect(url, connect_timeout=3)
    except Exception:  # noqa: BLE001 — preflight không được chết vì DB, chỉ báo FAIL
        return None
    try:
        with conn.cursor() as cur:
            cur.execute(sql)
            return list(cur.fetchall())
    except Exception:  # noqa: BLE001
        return None
    finally:
        conn.close()


# ── 1. Server :8888 DUY NHẤT + health + ready ─────────────────────────────────────────────────


def check_server() -> None:
    try:
        out = subprocess.run(["ss", "-ltnp"], capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.SubprocessError):
        out = ""
    listeners = [ln for ln in out.splitlines() if ":8888" in ln]
    # pid duy nhất? uvicorn --reload đẻ 2 process (parent + worker) trên CÙNG 1 dòng listen — đó là
    # BÌNH THƯỜNG. Bất thường là NHIỀU DÒNG listen (2 server thật) — án worker mồ côi 23/8, D-74.
    if len(listeners) > 1:
        record(
            FAIL,
            "Server :8888 duy nhất",
            f"{len(listeners)} tiến trình cùng nghe :8888",
            "pkill -9 -f uvicorn  → rồi dựng lại 1 server duy nhất (runbook A.1)",
        )
    elif not listeners:
        record(
            FAIL,
            "Server :8888 duy nhất",
            "KHÔNG ai nghe :8888",
            "cd backend && uv run uvicorn app.main:app --port 8888 --reload --timeout-graceful-shutdown 5",
        )
    else:
        record(PASS, "Server :8888 duy nhất", "đúng 1 tiến trình nghe :8888")

    code, body = _get("/api/health")
    if code == 200 and (body or {}).get("ok") is True:
        record(PASS, "BE health", '{"ok":true}')
    else:
        record(FAIL, "BE health", f"HTTP {code or 'không nối được'}", "xem log server; dựng lại theo runbook A.1")


def check_ready() -> None:
    code, body = _get("/api/ready")
    if code != 200 or not body:
        record(FAIL, "Probe /api/ready", f"HTTP {code or 'không nối được'}", "server chưa lên — làm mục trên trước")
        return
    comps = body.get("components") or body.get("checks") or []
    bad = [c for c in comps if str(c.get("status", "")).lower() not in ("ok", "pass", "healthy")]
    n = len(comps)
    if body.get("ready") is True and not bad:
        record(PASS, "Probe /api/ready", f"ready:true — {n}/{n} thành phần ok")
    else:
        names = ", ".join(f"{c.get('name')}={c.get('status')}" for c in bad) or "ready:false"
        record(FAIL, "Probe /api/ready", names, "xử thành phần degraded rồi mới đi tiếp (runbook A.2)")


# ── 2. Thư viện embed + cache model ───────────────────────────────────────────────────────────


def check_embed_libs() -> None:
    r = subprocess.run(
        [sys.executable, "-c", "import sentence_transformers, pyvi"], capture_output=True, text=True, timeout=120
    )
    if r.returncode == 0:
        record(PASS, "Thư viện embed", "import sentence_transformers, pyvi OK")
    else:
        record(
            FAIL,
            "Thư viện embed",
            (r.stderr or "").strip().splitlines()[-1:][0] if r.stderr else "import lỗi",
            "cd backend && uv sync --extra embed   ⚠️ CẤM `uv sync` TRẦN (gỡ mất lib embed — T23-4)",
        )


def check_hf_cache() -> None:
    hub = Path(os.environ.get("HF_HOME", Path.home() / ".cache" / "huggingface")) / "hub"
    hit = hub / HF_MODEL_DIR
    if hit.exists() and any(hit.rglob("*.safetensors")) or (hit.exists() and any(hit.rglob("pytorch_model.bin"))):
        record(PASS, "HF cache ấm", f"có {HF_MODEL_DIR}")
    elif hit.exists():
        record(
            FAIL,
            "HF cache ấm",
            f"{HF_MODEL_DIR} có thư mục nhưng THIẾU file trọng số",
            "tải lại model trước giờ diễn — tải live vừa lâu vừa dính rate-limit HF",
        )
    else:
        record(
            FAIL,
            "HF cache ấm",
            f"KHÔNG thấy {HF_MODEL_DIR} trong {hub}",
            "chạy 1 lần notes_search khi CÒN THỜI GIAN để nó tải (~518M), đừng để tải trên sân khấu",
        )


# ── 3. Knobs chính sách — IN GIÁ TRỊ cho người đối chiếu kịch bản ─────────────────────────────


def check_knobs() -> None:
    rows = _pg(
        f"SELECT key, value FROM assumptions WHERE key IN ({','.join(repr(k) for k in POLICY_KNOBS)}) ORDER BY key"
    )
    if rows is None:
        record(FAIL, "Knob chính sách", "không đọc được bảng assumptions", "kiểm DB/DATABASE_URL rồi chạy lại")
        return
    got = {k: v for k, v in rows}
    missing = [k for k in POLICY_KNOBS if k not in got]
    shown = " · ".join(f"{k}={got.get(k, '(THIẾU)')}" for k in POLICY_KNOBS)
    if missing:
        # D-121: knob bay mất → auto_approve_min fallback 0 → GIẾT SẠCH tự động tầng-1, im lặng.
        record(FAIL, "Knob chính sách", shown, "knob THIẾU → chạy lại migration/seed; thiếu min là tắt câm tầng-1 auto")
    else:
        record(
            MANUAL,
            "Knob chính sách",
            shown,
            "ĐỐI CHIẾU với kịch bản: mặc định demo tier2_auto_enabled=false; bật thì bật NGAY TRƯỚC màn, tắt ngay sau",
        )


# ── 4. Khoá LAB (chạy 3 file lock — không đụng DB) ────────────────────────────────────────────


def check_lab_lock() -> None:
    r = subprocess.run(
        ["uv", "run", "pytest", *LOCK_FILES, "-q", "--no-header"],
        capture_output=True,
        text=True,
        cwd=BACKEND,
        timeout=300,
    )
    tail = (r.stdout or "").strip().splitlines()[-1] if r.stdout else ""
    m = re.search(r"(\d+) passed", tail)
    n = int(m.group(1)) if m else 0
    m2 = re.search(r"(\d+) skipped", tail)
    skipped = int(m2.group(1)) if m2 else 0
    if r.returncode == 0 and n >= LOCK_EXPECTED:
        record(PASS, "Khoá LAB", f"{n} khoá đồng bộ (sàn {LOCK_EXPECTED})")
    elif r.returncode == 0 and skipped:
        # KHÔNG nói "LAB lệch" ở đây: skip gần như luôn là DB chưa sẵn (2/3 file mang requires_db).
        record(
            FAIL,
            "Khoá LAB",
            f"{n}/{LOCK_EXPECTED} pass, {skipped} SKIP — gần như chắc do DB chưa sẵn",
            "xử mục DB/knob phía trên TRƯỚC rồi chạy lại; ĐỪNG đi săn lệch LAB khi chưa loại trừ DB",
        )
    elif r.returncode == 0:
        record(
            FAIL,
            "Khoá LAB",
            f"pass {n} < SÀN {LOCK_EXPECTED}, 0 skip — nghi có khoá bị GỠ",
            "soát `handoff/01` xem con số chuẩn còn đúng không TRƯỚC khi kết luận LAB lệch",
        )
    else:
        record(FAIL, "Khoá LAB", tail or "pytest lỗi", "roles/** đã lệch LAB — KHÔNG diễn cho tới khi hiểu vì sao")


# ── 5. FE :5555 + cờ mock ─────────────────────────────────────────────────────────────────────


def check_frontend() -> None:
    if not _port_open(FE_PORT):
        record(
            FAIL,
            f"FE :{FE_PORT}",
            "không ai nghe cổng 5555",
            "cd frontend && VITE_API_PROXY_TARGET=http://localhost:8888 VITE_USE_MOCK_API=false "
            "npm run dev -- --port 5555 --strictPort",
        )
        return
    # Cờ mock nằm trong bundle dev do vite phục vụ; đọc được thì kiểm, không thì trả về MANUAL —
    # KHÔNG đoán bừa "chắc là đúng" (bẫy D-74 đã ăn cả team-lead lẫn architect).
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{FE_PORT}/", timeout=3) as r:  # noqa: S310 — host cố định
            ok = 200 <= int(r.status) < 400
    except (urllib.error.URLError, TimeoutError, OSError):
        ok = False
    if ok:
        record(
            MANUAL,
            f"FE :{FE_PORT} + cờ mock",
            "cổng 5555 sống",
            "TỰ SOÁT lệnh đã chạy có đủ VITE_USE_MOCK_API=false + VITE_API_PROXY_TARGET=:8888 "
            "— `npm run dev` TRẦN = MOCK + sai port (D-74)",
        )
    else:
        record(FAIL, f"FE :{FE_PORT}", "cổng mở nhưng không trả trang", "xem log vite")


# ── 6. Doorbell env ───────────────────────────────────────────────────────────────────────────


def check_doorbell() -> None:
    url = (os.environ.get("SHB_DOORBELL_URL") or "").strip()
    if not url:
        record(
            MANUAL,
            "Chuông cửa (doorbell)",
            "TẮT (SHB_DOORBELL_URL rỗng)",
            "kịch bản CÓ màn chuông cửa? → bật receiver `uv run python scripts/doorbell_echo.py` "
            "rồi export SHB_DOORBELL_URL=http://127.0.0.1:9099/doorbell và DỰNG LẠI server",
        )
        return
    m = re.match(r"https?://([^:/]+):?(\d+)?", url)
    host, port = (m.group(1), int(m.group(2) or 80)) if m else ("", 0)
    alive = _port_open(port) if host in ("127.0.0.1", "localhost") else None
    if alive is True:
        record(PASS, "Chuông cửa (doorbell)", f"BẬT → {url} (receiver đang nghe)")
    elif alive is False:
        record(
            FAIL,
            "Chuông cửa (doorbell)",
            f"BẬT → {url} nhưng KHÔNG ai nghe",
            "chạy `uv run python scripts/doorbell_echo.py` — chuông hỏng KHÔNG chặn phiếu, nhưng màn demo sẽ im lặng",
        )
    else:
        record(
            MANUAL,
            "Chuông cửa (doorbell)",
            f"BẬT → {url} (host ngoài, không tự kiểm được)",
            "tự xác nhận receiver phía kia đang sống",
        )


# ── 7. Ca rác + nhắc OTP ──────────────────────────────────────────────────────────────────────


def check_fixed_otp_env() -> None:
    """Tài khoản OTP ghim CÓ trong env của TIẾN TRÌNH SERVER hay không.

    Mục này sinh ra từ một blocker THẬT (25/8): server dựng thiếu `FIXED_OTP_ACCOUNTS` → mọi tài
    khoản demo `@example.test` chết câm, mà preflight lúc đó **báo xanh toàn bộ**. Nó để lọt đúng
    một lỗi ngày-diễn, nên đây là mục vá lỗ của chính preflight.

    Kiểm bằng cách **hỏi thẳng server** (POST thử OTP) chứ không đọc env shell hiện tại: env của
    SHELL này không nói gì về env của TIẾN TRÌNH đang chạy — đúng cái bẫy đã gây ra blocker."""
    body = json.dumps({"email": "admin-demo@example.test"}).encode()
    req = urllib.request.Request(  # noqa: S310 — host cố định
        f"{BE_URL}/api/auth/otp/request", data=body, headers={"Content-Type": "application/json"}, method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=5) as r:  # noqa: S310 — như trên
            code = int(r.status)
    except urllib.error.HTTPError as e:
        code = int(e.code)
    except (urllib.error.URLError, TimeoutError, OSError):
        record(FAIL, "OTP tài khoản ghim", "không gọi được server", "làm mục server phía trên trước")
        return
    if code == 200:
        record(PASS, "OTP tài khoản ghim", "admin-demo@example.test xin mã được (200)")
    elif code == 429:
        record(
            MANUAL,
            "OTP tài khoản ghim",
            "429 rate-limit — tài khoản SỐNG nhưng đang bị giới hạn",
            "đợi hết 15 phút; đừng thử lại liên tục kẻo tự khoá mình trước giờ diễn",
        )
    else:
        record(
            FAIL,
            "OTP tài khoản ghim",
            f"HTTP {code} — nhiều khả năng server dựng THIẾU env",
            "dựng lại server KÈM env: FIXED_OTP_ACCOUNTS=tester@example.test=111111,"
            "khach-demo@example.test=222222,admin-demo@example.test=333333 (nguồn docs/deploy.md)",
        )


def check_frontend_build() -> None:
    """`npm run build` app FE chính — MÁY-KIỂM, đỏ thì exit đỏ.

    Vì sao mục này tồn tại (bài học S28): app chính **VỠ BUILD từ S23** (một comment CSS chứa
    `*/`) và **sống 5 sprint** — vì không lệnh canonical nào chạy `npm run build`. `npm run dev`
    không bundle nên không lộ; `npm run test`/`typecheck` cũng không. Đúng lớp
    **"thứ-không-lệnh-nào-chạy"**: không ai sai, chỉ là không có phép đo nào chạm tới nó.

    ⚠️ Mục này **KHÔNG thay** `npm run test`/`npm run typecheck` (đã có chỗ khác). Nó bắt một lớp
    KHÁC: lỗi chỉ hiện lúc **bundle** — CSS parse, import chết, asset thiếu. Ba phép đo, ba lớp
    lỗi khác nhau; bỏ cái nào cũng để lọt đúng lớp của cái đó.

    ⚠️ Đây là mục DUY NHẤT của preflight có GHI đĩa (`frontend/dist/`) — xem docstring đầu file."""
    fe = REPO / "frontend"
    if not (fe / "package.json").exists():
        record(FAIL, "FE build (npm run build)", f"không thấy {fe}/package.json", "kiểm lại layout repo")
        return
    try:
        r = subprocess.run(["npm", "run", "build"], capture_output=True, text=True, cwd=fe, timeout=240)
    except subprocess.TimeoutExpired:
        record(
            FAIL,
            "FE build (npm run build)",
            "quá 240s — treo hoặc máy quá tải",
            "chạy tay `cd frontend && npm run build` xem nó dừng ở đâu",
        )
        return
    except OSError as e:
        record(FAIL, "FE build (npm run build)", f"không chạy được npm: {e}", "kiểm node/npm đã cài chưa")
        return
    if r.returncode == 0:
        record(PASS, "FE build (npm run build)", "bundle được, exit 0")
    else:
        tail = [ln for ln in ((r.stderr or "") + (r.stdout or "")).strip().splitlines() if ln.strip()][-3:]
        record(
            FAIL,
            "FE build (npm run build)",
            " | ".join(tail) or f"exit {r.returncode}",
            "cd frontend && npm run build  → sửa tới khi exit 0. KHÔNG diễn với app chính vỡ build.",
        )


def check_responsive_reminder() -> None:
    """Không tự động hoá được ở môi trường này: browser-tool giữ viewport cố định 1272 và
    `resize_window` là no-op, nên KHÔNG có phép đo thật cho breakpoint. Ghi thành MANUAL thay vì
    giả vờ kiểm được — mục MANUAL không làm đỏ exit code (xem docstring đầu file)."""
    record(
        MANUAL,
        "Responsive breakpoint",
        "máy không đo được (viewport cố định, resize là no-op)",
        "kéo cửa sổ qua các mốc ~1200 / ~900 / ~640 và nhìn 3 màn chính (chat · Tower · widget nhúng)",
    )


def check_junk_convs() -> None:
    rows = _pg("SELECT count(*) FROM conversations WHERE title ILIKE '%Ca nhúng%' OR title ILIKE '%T2_-%'")
    if rows is None:
        record(FAIL, "Ca rác trong danh sách", "không đọc được bảng conversations", "kiểm DB rồi chạy lại")
        return
    n = int(rows[0][0])
    if n == 0:
        record(PASS, "Ca rác trong danh sách", "0 ca test còn sót")
    else:
        record(
            MANUAL,
            "Ca rác trong danh sách",
            f"{n} ca test/nhúng còn trong danh sách",
            "giám khảo sẽ THẤY chúng khi mở Tower — xoá trước giờ diễn nếu không nằm trong kịch bản",
        )


def check_otp_reminder() -> None:
    record(
        MANUAL,
        "OTP rate-limit",
        "không kiểm được từ ngoài (giới hạn IN-MEMORY, 15 phút)",
        "ĐĂNG NHẬP SẴN mọi phiên cần diễn (khách + admin) TRƯỚC giờ — dính limit trên sân khấu "
        "thì KHÔNG reset được từ ngoài (runbook A.6)",
    )


def check_semantic_warmup_reminder() -> None:
    record(
        MANUAL,
        "Mồi semantic-search",
        "phải làm SAU MỖI lần server restart (kể cả --reload tự restart)",
        "gọi 1 lần notes_search bằng ca bank bất kỳ — lần đầu mỗi process ~9s nạp model, sau đó 0.1s",
    )


# ── in kết quả ────────────────────────────────────────────────────────────────────────────────


# ── so-script-vs-canonical (T30-3b) ───────────────────────────────────────────────────────────
# Bắt đúng loại drift vừa sinh ra D-?? (T30-3): `restart-server.sh` còn dựng :8000 sau khi canonical
# đã chuyển :8888 từ D-74 — script "chạy được" nên không ai thấy, mà nó dựng NHẦM CỬA: người restart
# tin server mới đã lên, thật ra đang đo tiến trình cũ. Lớp lỗi "hệ tự nói sai về chính nó".
# Đọc CANONICAL từ CLAUDE.md §1 (nguồn sự thật), so với script — KHÔNG gõ cứng 8888 ở đây, vì gõ
# cứng thì chính mục check này thành chỗ drift thứ ba.

_CANON_RE = re.compile(r"`(uv run uvicorn app\.main:app[^`]*)`", re.S)


def canonical_drift(claude_md: str, script: str) -> list[str]:
    """Chỗ lệch giữa lệnh CANONICAL (CLAUDE.md) và lệnh script thật chạy. Rỗng = khớp.

    HÀM THUẦN để test được cả nhánh ĐỎ (T28-10: check phải tự chứng minh nó đỏ được, không thì nó
    là đồ trang trí). Đọc khối backtick TRẢI NHIỀU DÒNG — lệnh canonical xuống dòng giữa chừng, kiểu
    parser-theo-dòng sẽ trượt đúng chỗ đó."""
    m = _CANON_RE.search(claude_md)
    if not m:
        return ["không tìm thấy lệnh canonical `uv run uvicorn app.main:app ...` trong CLAUDE.md"]
    canon = " ".join(m.group(1).split())
    out: list[str] = []

    canon_port = re.search(r"--port\s+(\d+)", canon)
    script_port = re.search(r"^PORT=(\d+)", script, re.M)
    if not canon_port:
        out.append("lệnh canonical không nêu --port")
    elif not script_port:
        out.append("script không khai PORT=<số>")
    elif canon_port.group(1) != script_port.group(1):
        out.append(f"PORT lệch: canonical :{canon_port.group(1)} vs script :{script_port.group(1)}")

    # cờ start của script: gom cả dòng nối `\`
    body = re.sub(r"\\\s*\n\s*", " ", script)
    start = re.search(r"uv run uvicorn app\.main:app[^\n>]*", body)
    if not start:
        out.append("script không có lệnh `uv run uvicorn app.main:app`")
        return out
    script_flags = set(re.findall(r"--[a-z][a-z-]*", start.group(0)))
    for flag in set(re.findall(r"--[a-z][a-z-]*", canon)) - {"--port"}:
        if flag not in script_flags:
            out.append(f"script THIẾU cờ canonical `{flag}`")
    if "--reload" in script_flags:
        m2 = re.search(r"--timeout-graceful-shutdown\s+(\S+)", start.group(0))
        if not m2:
            out.append("có --reload mà THIẾU --timeout-graceful-shutdown (D-74: reload chờ SSE → wedge server)")
    return out


def check_script_vs_canonical() -> None:
    """Lệnh trong `restart-server.sh` có còn khớp CANONICAL ở CLAUDE.md §1 không."""
    md = REPO / "CLAUDE.md"
    sh = REPO / "scripts" / "restart-server.sh"
    if not md.exists() or not sh.exists():
        record(FAIL, "so-script-vs-canonical", f"thiếu file (CLAUDE.md={md.exists()} script={sh.exists()})",
               "kiểm lại repo root")
        return
    drift = canonical_drift(md.read_text(encoding="utf-8"), sh.read_text(encoding="utf-8"))
    if drift:
        record(FAIL, "so-script-vs-canonical", "; ".join(drift),
               "sửa scripts/restart-server.sh cho khớp CLAUDE.md §1 (hoặc ngược lại nếu canonical đã đổi)")
    else:
        record(PASS, "so-script-vs-canonical", "restart-server.sh khớp lệnh canonical CLAUDE.md §1")


def main() -> int:
    print("\n" + "═" * 78)
    print("  PREFLIGHT NGÀY DIỄN — checklist A (handoff/07-runbook-demo.md)")
    print("═" * 78)

    for fn in (
        check_server,
        check_ready,
        check_embed_libs,
        check_hf_cache,
        check_knobs,
        check_lab_lock,
        check_frontend,
        check_doorbell,
        check_fixed_otp_env,
        check_script_vs_canonical,
        check_frontend_build,
        check_junk_convs,
        check_otp_reminder,
        check_semantic_warmup_reminder,
        check_responsive_reminder,
    ):
        try:
            fn()
        except Exception as e:  # noqa: BLE001 — một mục hỏng KHÔNG được làm chết cả bảng
            record(FAIL, fn.__name__, f"mục tự lỗi: {e}", "báo backend — preflight có bug, không phải hệ hỏng")

    width = max(len(name) for _, name, _, _ in results)
    for status, name, detail, fix in results:
        print(f"\n{_ICON[status]} {status:6} {name:<{width}}  {detail}")
        if fix and status != PASS:
            print(f"          → {fix}")

    machine = [r for r in results if r[0] != MANUAL]
    failed = [r for r in machine if r[0] == FAIL]
    manual = [r for r in results if r[0] == MANUAL]

    print("\n" + "─" * 78)
    print(f"  Máy kiểm được : {len(machine) - len(failed)}/{len(machine)} PASS")
    print(f"  Cần mắt người : {len(manual)} mục — ĐỌC LẠI phần 👁 ở trên, máy KHÔNG thay được")
    if failed:
        print(f"\n  ❌ CHƯA SẴN SÀNG — {len(failed)} mục hỏng: " + ", ".join(n for _, n, _, _ in failed))
    else:
        print("\n  ✅ Mọi mục máy kiểm được đều ĐẠT. Còn lại là việc của người (phần 👁).")
    print("─" * 78 + "\n")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
