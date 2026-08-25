#!/usr/bin/env bash
# restart-server.sh — restart BE AN TOÀN theo lệnh CANONICAL ở CLAUDE.md §1 (D-38/D-74).
#
#   Dùng:  scripts/restart-server.sh            (hỏi confirm nếu có ca đang chạy)
#          scripts/restart-server.sh -y          (bỏ confirm — CHỈ khi chắc không ai dùng)
#          SHB_DOORBELL_URL=... scripts/restart-server.sh   (bơm env mới vào server)
#
# ── VÌ SAO BẢN NÀY VIẾT LẠI (T30-3) ────────────────────────────────────────────────────────────
# Bản cũ là DI TÍCH thời trước D-74 và đã nói SAI về chính hệ — chạy nó gây 3 hậu quả âm thầm:
#   1. dựng :8000 trong khi canonical là **:8888** → "restart xong" mà cửa thật vẫn là server cũ;
#   2. KHÔNG mang `FIXED_OTP_ACCOUNTS` (biến này KHÔNG nằm trong `.env`, chỉ sống trong tiến trình)
#      → kill là MẤT, OTP demo chết — đội đã ăn đúng blocker này một lần;
#   3. mặc định `DEV_SKIP_AUTH=1` → **mọi request thành admin** (D-39) mà không ai bấm gì cả.
# Cái thứ 3 nguy nhất vì nó im lặng: hệ vẫn "chạy", chỉ là không còn auth.
#
# ── 3 LUẬT CỦA BẢN NÀY ─────────────────────────────────────────────────────────────────────────
# A. Lệnh start lấy NGUYÊN VĂN theo CLAUDE.md §1 — sửa canonical ở đó thì sửa cả ở đây, đừng để
#    lệch lần nữa (mục `so-script-vs-canonical` trong preflight bắt việc này).
# B. `DEV_SKIP_AUTH` **KHÔNG BAO GIỜ mặc định**. Ai cần thì tự truyền khi gọi, và script GÀO LÊN.
# C. Chụp `/proc/<pid>/environ` TRƯỚC kill (D-157) rồi **mang lại** biến app thật sự đọc — danh sách
#    biến DERIVE từ chính source `backend/app/**` nên không phải gõ tay (gõ tay là nguồn drift kế).
#    Dò bằng AST: bắt `os.environ.get` · `os.getenv` · `_env_bool`, kể cả khi tên biến đi qua HẰNG
#    SỐ CÓ TÊN (`_URL_ENV = "SHB_DOORBELL_URL"`). ⚠️ GIỚI HẠN còn lại: tên biến dựng ĐỘNG lúc chạy
#    (nối chuỗi, f-string, đọc từ dict) thì KHÔNG dò được — đừng khai báo env kiểu đó.
#    (Lịch sử 2 lần trượt trong 1 ngày: bản grep-theo-dòng trượt `GOOGLE_OAUTH_REDIRECT_URI` (khai
#    nhiều dòng) + 4 biến qua `_env_bool`; bản regex kế trượt `SHB_DOORBELL_URL` (qua hằng có tên) —
#    tức trượt đúng biến của tính năng mà script này đi bật. Tester bắt, không phải tao.)
set -euo pipefail

PORT=8888                       # canonical D-74 — DUY NHẤT, cấm mọc port
REPO_ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
DB_URL="${DATABASE_URL:-postgresql://shb:shb@localhost:5432/shb}"
FORCE="${1:-}"
STAMP="$(date +%Y%m%d-%H%M%S)"
SNAP_DIR="/tmp/shb-restart-$STAMP"

# ── 1. SOÁT CA LIVE trước kill: restart GIẾT subagent in-flight ────────────────────────────────
running=$(psql "$DB_URL" -tA -c \
  "SELECT count(*) FROM tasks WHERE status IN ('running','queued')" 2>/dev/null || echo "?")
if [ "$running" != "0" ] && [ "$running" != "?" ]; then
  echo "⚠️  CÓ CA ĐANG CHẠY ($running task running/queued) — restart SẼ GIẾT (kết quả: task 'failed'"
  echo "    reason='server restart'; tester/E2E đang đo sẽ phải đo lại từ đầu)."
  psql "$DB_URL" -tA -c \
    "SELECT '   - '||role||' ['||status||'] conv='||left(conv_id,8) FROM tasks \
     WHERE status IN ('running','queued') ORDER BY queued_at" 2>/dev/null || true
  if [ "$FORCE" != "-y" ]; then
    read -r -p "Tiếp tục restart (giết các task trên)? [y/N] " ans
    [ "$ans" = "y" ] || [ "$ans" = "Y" ] || { echo "HỦY restart — chờ ca xong."; exit 1; }
  else
    echo "   (-y: bỏ confirm)"
  fi
elif [ "$running" = "?" ]; then
  echo "⚠️  KHÔNG query được DB — KHÔNG biết có ca live. Kiểm tay trước khi -y."
  [ "$FORCE" = "-y" ] || { echo "HỦY — chạy -y nếu chắc không ai dùng."; exit 1; }
fi

# ── 2. CHỤP ENVIRON TRƯỚC KILL (D-157) ────────────────────────────────────────────────────────
mkdir -p "$SNAP_DIR"
old_pids=$(ss -ltnp 2>/dev/null | grep ":$PORT " | grep -oP 'pid=\K[0-9]+' | sort -u || true)
carry_file="$SNAP_DIR/carry.env"
: > "$carry_file"
if [ -n "$old_pids" ]; then
  for p in $old_pids; do
    tr '\0' '\n' < "/proc/$p/environ" > "$SNAP_DIR/environ-$p.txt" 2>/dev/null || true
  done
  echo "→ đã chụp environ server cũ → $SNAP_DIR (D-157: chụp TRƯỚC kill, mất là không lấy lại được)"

  # Biến app THẬT SỰ đọc. Dùng python3 (không phải grep theo DÒNG) vì lời gọi có thể XUỐNG DÒNG
  # giữa `(` và tên biến — grep dòng trượt đúng kiểu đó, và đã trượt thật ở bản đầu.
  app_vars=$(python3 - "$REPO_ROOT_DIR/backend/app" <<'PYEOF' || true
import ast, pathlib, sys

# Dò bằng AST, KHÔNG bằng regex: lời gọi có thể xuống dòng, VÀ tên biến có thể đi qua HẰNG SỐ CÓ TÊN
# (`_URL_ENV = "SHB_DOORBELL_URL"` rồi `os.environ.get(_URL_ENV)`). Regex trượt cả hai kiểu — kiểu
# thứ hai đã làm trượt đúng `SHB_DOORBELL_URL`, tức biến của CHÍNH tính năng script này đi bật
# (tester bắt 25/8). Ở đây resolve Name → hằng chuỗi module-level.
READERS = {"get", "getenv", "_env_bool"}
names = set()
for f in pathlib.Path(sys.argv[1]).rglob("*.py"):
    try:
        tree = ast.parse(f.read_text(encoding="utf-8", errors="ignore"))
    except SyntaxError:
        continue
    consts = {}
    for n in tree.body:
        if isinstance(n, ast.Assign) and isinstance(n.value, ast.Constant) and isinstance(n.value.value, str):
            for t in n.targets:
                if isinstance(t, ast.Name):
                    consts[t.id] = n.value.value
    for n in ast.walk(tree):
        if not isinstance(n, ast.Call) or not n.args:
            continue
        fn = n.func.attr if isinstance(n.func, ast.Attribute) else (n.func.id if isinstance(n.func, ast.Name) else "")
        if fn not in READERS:
            continue
        a = n.args[0]
        v = a.value if isinstance(a, ast.Constant) and isinstance(a.value, str) else consts.get(getattr(a, "id", None))
        if v and v.isupper():
            names.add(v)
print(" ".join(sorted(names)))
PYEOF
)
  snap=$(ls "$SNAP_DIR"/environ-*.txt 2>/dev/null | head -1 || true)
  if [ -n "$snap" ]; then
    for v in $app_vars; do
      # DEV_SKIP_AUTH KHÔNG BAO GIỜ được mang tự động (luật B) — phải người bấm mới có.
      [ "$v" = "DEV_SKIP_AUTH" ] && continue
      # đã set sẵn ở shell gọi → ưu tiên giá trị MỚI, không đè bằng giá trị cũ
      [ -n "${!v:-}" ] && continue
      line=$(grep -m1 "^$v=" "$snap" 2>/dev/null || true)
      [ -n "$line" ] && printf '%s\n' "$line" >> "$carry_file"
    done
  fi
  if [ -s "$carry_file" ]; then
    echo "→ mang sang server mới $(wc -l < "$carry_file") biến đang sống: $(cut -d= -f1 "$carry_file" | tr '\n' ' ')"
  else
    echo "→ server cũ không có biến app-đọc nào cần mang"
  fi
else
  echo "→ không thấy server nào giữ :$PORT (khởi động lần đầu?) — không có environ để chụp"
fi

# ── 3. KILL CẢ CÂY + soát chủ port bằng ss (pkill BÁO SẠCH mà port vẫn bị giữ — án worker mồ côi;
#      cmdline của reload-worker KHÔNG chứa chữ "uvicorn" nên pattern pkill trượt nó) ────────────
echo "→ kill uvicorn :$PORT ..."
pkill -f "uvicorn app.main" 2>/dev/null || true
fuser -k "$PORT/tcp" 2>/dev/null || true
sleep 2
holder=$(ss -ltnp 2>/dev/null | grep ":$PORT " || true)
if [ -n "$holder" ]; then
  echo "⚠️  còn tiến trình GIỮ :$PORT sau pkill — kill -9 cả cây:"; echo "    $holder"
  pkill -9 -f "uvicorn app.main" 2>/dev/null || true
  fuser -k -9 "$PORT/tcp" 2>/dev/null || true
  sleep 2
  holder=$(ss -ltnp 2>/dev/null | grep ":$PORT " || true)
  [ -n "$holder" ] && { echo "❌ VẪN có tiến trình giữ :$PORT — DỪNG, soát tay (ss -ltnp), đừng dựng chồng."; exit 1; }
fi
echo "→ :$PORT đã sạch (soát bằng ss, không tin pkill)"

# ── 4. NẠP .env (SMTP/provider) — parse từng dòng, KHÔNG `source` (value có space) ─────────────
if [ -f "$REPO_ROOT_DIR/.env" ]; then
  while IFS= read -r line || [ -n "$line" ]; do
    case "$line" in ''|'#'*) continue ;; esac
    [ "${line#*=}" = "$line" ] && continue
    export "${line%%=*}=${line#*=}"
  done < "$REPO_ROOT_DIR/.env"
  echo "→ đã nạp .env"
else
  echo "⚠️  KHÔNG có .env — mail no-op + provider thiếu key"
fi
# biến mang từ server cũ (sau .env: environ đang chạy là nguồn thật hơn file)
if [ -s "$carry_file" ]; then
  while IFS= read -r line || [ -n "$line" ]; do
    [ -n "$line" ] && export "${line%%=*}=${line#*=}"
  done < "$carry_file"
fi

# ── 5. CẢNH BÁO DEV_SKIP_AUTH (luật B — D-39: mọi request thành admin, KHÔNG được âm thầm) ─────
if [ -n "${DEV_SKIP_AUTH:-}" ] && [ "${DEV_SKIP_AUTH}" != "0" ]; then
  echo ""
  echo "🔴🔴🔴 DEV_SKIP_AUTH=${DEV_SKIP_AUTH} — MỌI REQUEST SẼ ĐƯỢC COI LÀ ADMIN (D-39) 🔴🔴🔴"
  echo "🔴 KHÔNG dùng cho demo/đo thật. Chỉ đúng khi mày CỐ Ý bật cho luồng dev."
  echo ""
  sleep 3
fi

# ── 6. START — lệnh CANONICAL CLAUDE.md §1 (:8888 · --reload · graceful-5) ─────────────────────
cd "$REPO_ROOT_DIR/backend"
DATABASE_URL="$DB_URL" nohup uv run uvicorn app.main:app \
  --port "$PORT" --reload --timeout-graceful-shutdown 5 > "/tmp/srv${PORT}.log" 2>&1 &
sleep 6

# ── 7. HEALTH-CHECK ───────────────────────────────────────────────────────────────────────────
if curl -sf "http://localhost:$PORT/api/health" >/dev/null 2>&1; then
  pid=$(ss -ltnp 2>/dev/null | grep ":$PORT " | grep -oP 'pid=\K[0-9]+' | head -1 || echo "?")
  echo "✅ server :$PORT lên lúc $(date '+%H:%M:%S') pid=$pid — health OK. RE-CURL TỪ ĐÂY."
  echo "   environ server cũ giữ tại: $SNAP_DIR"
else
  echo "❌ health-check FAIL — xem /tmp/srv${PORT}.log ; environ cũ vẫn ở $SNAP_DIR"
  exit 1
fi
