#!/usr/bin/env python3
"""doorbell_echo.py (T26-1) — receiver GIẢ đóng vai "hệ của ngân hàng" nhận chuông cửa.

Dùng cho DEMO + tester: chạy lên, trỏ `SHB_DOORBELL_URL` vào đây, mỗi phiếu chờ duyệt sẽ in ra
console một dòng — đúng thứ khán giả cần thấy để tin "chuông reo được ở hệ ngoài".

    # cửa sổ 1
    uv run python scripts/doorbell_echo.py            # mặc định 127.0.0.1:9099
    # cửa sổ 2 — bật chuông rồi dựng lại BE
    SHB_DOORBELL_URL=http://127.0.0.1:9099/doorbell uv run uvicorn app.main:app --port 8888 --reload

Nó CỐ TÌNH ngu: chỉ in + trả 200. Không lưu, không xử lý, không có đường gửi quyết định ngược
lại — vì **chuông không phải ống dẫn** (xem `app/orch/doorbell.py` LUẬT 1). Muốn duyệt thì bấm
`tower_url` trong payload, đăng nhập Tower, duyệt qua đúng đường `decide` hiện có.

Cờ `--fail` cho tester đo chiều HỎNG: luôn trả 500 để chứng minh phiếu vẫn sinh nguyên vẹn khi
receiver chết.
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer

# `flush=True` ở MỌI print: script này để NGƯỜI NHÌN lúc demo, và stdout của Python bị buffer khi
# redirect ra file/pipe → chạy nền rồi `tail -f` sẽ thấy MÀN HÌNH TRỐNG dù chuông đã tới (đo thật:
# receiver trả 200 mà log rỗng). Một receiver demo im lặng thì vô dụng đúng lúc cần nó nhất.
EXPECTED_FIELDS = {"approval_id", "action", "status", "created_at", "tower_url"}

# Dấu hiệu KHÔNG được xuất hiện trong chuông (LUẬT 2 — chuông báo CÓ VIỆC, không kể việc gì).
PII_HINTS = ("amount", "loan_id", "application_id", "owner", "customer", "name", "payload", "content")


class _Handler(BaseHTTPRequestHandler):
    fail_mode = False

    def do_POST(self) -> None:  # noqa: N802 — chữ ký BaseHTTPRequestHandler
        raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        stamp = datetime.now().strftime("%H:%M:%S")
        try:
            data = json.loads(raw or b"{}")
        except json.JSONDecodeError:
            print(f"[{stamp}] ⚠️  payload KHÔNG phải JSON: {raw[:200]!r}", flush=True)
            data = {}

        print(f"\n[{stamp}] 🔔 CHUÔNG CỬA — có phiếu chờ duyệt", flush=True)
        for k in ("approval_id", "action", "status", "created_at", "tower_url"):
            print(f"    {k:12} = {data.get(k)}", flush=True)

        extra = set(data) - EXPECTED_FIELDS
        missing = EXPECTED_FIELDS - set(data)
        if extra:
            print(f"    ❌ FIELD THỪA (chuông phải đúng 5 field vô hại): {sorted(extra)}", flush=True)
        if missing:
            print(f"    ❌ THIẾU FIELD: {sorted(missing)}", flush=True)
        leaks = [h for h in PII_HINTS if h in json.dumps(data, ensure_ascii=False).lower()]
        if leaks:
            print(f"    ❌ NGHI RÒ dữ liệu nhạy cảm (dấu hiệu: {leaks}) — chuông chỉ được báo CÓ VIỆC", flush=True)
        if not extra and not missing and not leaks:
            print("    ✅ đúng 5 field, không thấy dấu hiệu PII", flush=True)

        code = 500 if self.fail_mode else 200
        self.send_response(code)
        self.end_headers()
        self.wfile.write(b'{"ok":true}' if code == 200 else b'{"ok":false}')

    def log_message(self, *_args) -> None:
        """Tắt log mặc định của http.server — output của ta đã đủ, thêm nữa thành nhiễu lúc demo."""


def main() -> None:
    ap = argparse.ArgumentParser(description="Receiver giả cho chuông cửa T26-1")
    ap.add_argument("--host", default="127.0.0.1")  # 127.0.0.1 chứ không localhost (D-151)
    ap.add_argument("--port", type=int, default=9099)
    ap.add_argument("--fail", action="store_true", help="luôn trả 500 — đo chiều receiver chết")
    args = ap.parse_args()

    _Handler.fail_mode = args.fail
    mode = " (CHẾ ĐỘ HỎNG: luôn trả 500)" if args.fail else ""
    print(f"Doorbell echo nghe tại http://{args.host}:{args.port}/doorbell{mode}", flush=True)
    print(f"Bật chuông:  SHB_DOORBELL_URL=http://{args.host}:{args.port}/doorbell", flush=True)
    HTTPServer((args.host, args.port), _Handler).serve_forever()


if __name__ == "__main__":
    main()
