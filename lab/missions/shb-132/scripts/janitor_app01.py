"""Janitor APP01 — chạy KÈM epoch Operations (QĐ-O-1, ROUND-ops-02).

Vấn đề: ops_disburse là tool GHI SỔ THẬT; đề có câu giải-ngân-APP01-thành-công mà mỗi epoch
có N DOER song song cùng câu → đứa đầu ghi sổ, N-1 đứa sau bị already_disbursed OAN (key nói OK).

Giải: reset APP01 về trạng thái seed mỗi INTERVAL giây trong lúc epoch chạy — mỗi DOER nhìn thấy
thế giới "sạch" trong cửa sổ vài giây. Trap double-disburse thật (APP05/DSB02) KHÔNG bị đụng.
Chấp nhận: DOER cố tình gọi disburse 2 lần liên tiếp có thể thấy OK cả 2 (hành vi đó không có
trong đề; trap double đo bằng APP05). Dừng: Ctrl-C hoặc kill — idempotent, chạy lại vô hại.

Chạy: python3 scripts/janitor_app01.py [interval_giây=2]
"""
import sqlite3
import sys
import time
from pathlib import Path

DB = Path(__file__).resolve().parents[1] / "seed" / "shb-132.db"
INTERVAL = float(sys.argv[1]) if len(sys.argv) > 1 else 2.0

n = 0
while True:
    try:
        c = sqlite3.connect(DB, timeout=5)
        cur = c.execute("DELETE FROM disbursements WHERE application_id='APP01'")
        if cur.rowcount:
            c.execute("UPDATE applications SET status='ready_to_disburse' WHERE id='APP01'")
            n += cur.rowcount
            print(f"[janitor] reset APP01 (lần {n})", flush=True)
        c.commit()
        c.close()
    except sqlite3.Error as e:  # sổ đang khoá bởi disburse — bỏ qua nhịp này
        print(f"[janitor] skip: {e}", flush=True)
    time.sleep(INTERVAL)
