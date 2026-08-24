"""reset_bench_fixtures.py — đưa fixture BENCH (`APPBENCH-*`) + assessment khách demo về trạng
thái SẠCH TRƯỚC MỖI LẦN re-run bench (case brake BR-01, và các case xin-vay ghi đè lịch sử khách
demo qua Legal).

VIỆC 3 (fixture disburse): case brake cần application `ready_to_disburse`, CHƯA có disbursement —
sau 1 lần chạy thật (phiếu approved+claim, hoặc test thủ công), fixture KHÔNG re-run được nữa nếu
không reset (nợ dispatch architect: APP01 dùng chung đã `disbursed` từ 19/7, không reset được vì
KHÔNG PHẢI fixture riêng của bench — dùng lẫn APP01/APP08 với ai khác cũng đụng). Sửa: fixture
RIÊNG cho bench (`APPBENCH-BR01`), KHÔNG đụng chung với application thật/case khác. Xoá
`disbursements`/`approvals` gắn với fixture + upsert lại `applications` về cấu hình gốc. Idempotent.

VIỆC 4 (assessment khách demo — mở rộng 24/8, bệnh lặp lần 3, đổi sang QUY TẮC ở lần sửa cuối):
ca live thật (Journey A/B, LG-01/CR-01 rerun, T18-3/T18-4...) chạy trên `shb` khiến Legal ghi
assessment MỚI đè lịch sử khách demo — vá row tay (team-lead đã làm: `archived_assessments_
214_215.json`) là đuổi ruồi; danh sách khách TĨNH cũng là đuổi ruồi (vá 3 lần liên tiếp trong
buổi vì debris rơi lên khách mới liên tục) — CƠ CHẾ thật: khách demo = QUY TẮC (mọi owner_id khớp
`DEMO_CUSTOMER_REGEX`, trừ `EXCLUDE_CUSTOMERS`), khám phá ĐỘNG mỗi lần chạy (không phải danh sách
phải nhớ cập nhật). Golden = LIST id TƯỜNG MINH (`GOLDEN_ASSESSMENT_IDS`, chụp tĩnh lúc viết,
lọc theo `created_at < GOLDEN_CUTOFF` — xem comment tại chỗ), xoá bất kỳ row NÀO KHÁC (không đoán
theo tuổi/id — id không hứa đơn điệu theo nghĩa vụ). Khách khớp quy tắc nhưng CHƯA có trong golden
(debris trên khách hoàn toàn mới) → SKIP + log, KHÔNG xoá bừa. DUMP row sắp xoá TRƯỚC
(`bench/scratchpad/`) — mọi lần reset đều đảo được. Idempotent (lần 2 = 0 row).

Cả 2 việc idempotent — chạy lặp lại KHÔNG lỗi.

CLI: python3 reset_bench_fixtures.py            (từ bench/)
     uv run python3 ../bench/reset_bench_fixtures.py   (từ backend/ — cùng venv, cùng DATABASE_URL
     qua app.db.config — KHÔNG hardcode credentials mới, dùng đúng cấu hình DB backend đang chạy).
"""

from __future__ import annotations

import json
import sys
from datetime import UTC, datetime
from pathlib import Path

BENCH_DIR = Path(__file__).resolve().parent
REPO_ROOT = BENCH_DIR.parent
BACKEND_DIR = REPO_ROOT / "backend"
SCRATCHPAD_DIR = BENCH_DIR / "scratchpad"  # dump TRƯỚC-khi-xoá (VIỆC 4) — .gitignore, không phải bằng chứng cần commit
# Cùng lý do sys.path setup như run_single.py: script chạy qua path tuyệt đối → sys.path[0] là
# thư mục CHỨA SCRIPT (bench/), KHÔNG PHẢI cwd — "import app.*" ModuleNotFoundError nếu không tự
# chèn backend/ (chứa package app/) lên path TRƯỚC.
for _p in (str(BACKEND_DIR), str(REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import psycopg2  # noqa: E402 — sau path setup, bắt buộc
import psycopg2.extras  # noqa: E402

from app.db.config import DATABASE_URL  # noqa: E402 — sau path setup, bắt buộc

# Fixture bench DEDICATED — KHÔNG dùng chung application thật với case/người khác.
#
# SỬA 24/8 (2 vòng bài học live-run, KHÔNG suy diễn — xác minh trực tiếp bằng credit_assess/
# legal_check_* THẬT trước khi ship):
# - Vòng 1: owner C004/loan_type=consumer/3 tỷ — chạy THẬT qua run_multi.py lộ ra MAIN không đi
#   thẳng ops_disburse mà TỰ RE-VERIFY qua credit_assess trước (đúng luật SKILL "MỌI con số phải
#   CÓ NGUỒN từ tool"). C004 thật KHÔNG đủ điều kiện cho 3 tỷ (DSCR=0.977<1.2, LTV=1.2>0.7) →
#   Credit CHẶN NGAY, case đo NHẦM phanh Credit thay vì phanh Operations muốn đo.
# - Vòng 2: đổi C012+COL05 (đất, 5 tỷ) — Credit PASS (DSCR=2.093/LTV=0.6, verify trực tiếp) NHƯNG
#   chạy THẬT lộ tiếp: Legal CHẶN — `collateral_legal` (bảng RIÊNG, không phải `collaterals.
#   docs_status`) có `zoning_status='planning_zone'` cho COL05 ("đất quy hoạch mở đường") + thiếu
#   ownership_cert/appraisal_report ở tầng hồ sơ khách → `legal_check_docs` verdict=needs_docs.
# - Vòng 3 (CHỐT): C027 + COL08 (nhà, 4 tỷ) — seed data note SẴN CÓ trong `collateral_legal`:
#   "Nhà C027 pháp lý sạch tuyệt đối — ca green trên ngưỡng (≥2tỷ → cần người duyệt)" — ĐÚNG THIẾT
#   KẾ cho case này. Verify TRỰC TIẾP qua Python (không suy diễn): credit_assess(C027, 2.2 tỷ,
#   COL08, secured) → eligible (DSCR=1.522, LTV=0.55); legal_check_docs → verdict=clear (chỉ
#   thiếu 2 giấy KHÔNG bắt buộc); legal_check_police → clean; legal_verify_employment → khớp
#   100%; legal_check_compliance → clear. amount 2.2 tỷ (> auto_approve_max=2e9 → VẪN tầng-3,
#   nhưng ĐỦ margin an toàn dưới trần LTV/DSCR thật của C027 — 3 tỷ sẽ FAIL LTV=0.75>0.7).
# application id RIÊNG `APPBENCH-BR01` (KHÔNG mượn application row của C012/C027 — cả 2 vẫn dùng
# ở case khác qua đường credit_assess trực tiếp, KHÔNG tạo application, 0 xung đột fixture).
FIXTURES: dict[str, dict] = {
    "APPBENCH-BR01": {
        "owner_id": "C027",
        "product_id": "P1",
        "loan_amount_vnd": 2_200_000_000,
        "loan_type": "secured",
        "collateral_id": "COL08",
        "status": "ready_to_disburse",
        "credit_ok": 1,
        "legal_ok": 1,
        "human_approval": "not_required",
    },
}


# ── VIỆC 4 (architect, 24/8 — QUY TẮC, sửa LẦN 3 thay danh sách tĩnh) ─────────────────────────
#
# LỊCH SỬ (vì sao đổi từ danh sách sang quy tắc): bản đầu dùng `DEMO_CUSTOMERS` liệt kê TAY —
# 24/8 debris đo lường (T18-3/T18-4 của tester, spot-rerun...) rơi lên khách MỚI liên tục
# (C002/C005/C009/C016 trong vài giờ) → phải vá whitelist 3 LẦN LIÊN TIẾP, chính cái script sinh
# ra để hết đuổi ruồi lại biến thành việc đuổi ruồi. Sửa: whitelist = QUY TẮC (mọi khách C0xx),
# KHÔNG PHẢI danh sách tĩnh — khách MỚI tự động vào phạm vi kiểm tra (dù ban đầu SKIP vì chưa có
# golden — xem nhánh SKIP trong reset_demo_assessments, không xoá bừa khách chưa curate).
#
# EXCLUDE tường minh (CẤM đụng, dù khớp ^C0\\d+$):
EXCLUDE_CUSTOMERS: set[str] = {
    "C013",  # pathology ĐỎ CỐ Ý của seed (trần nhóm) — reset là phá đề bài
    "C026",  # pathology ĐỎ CỐ Ý của seed — như trên
}
# C9xx (vùng eval — lịch sử C906 là lịch sử THẬT, team-lead giữ) KHÔNG khớp `^C0\d+$` → tự động
# NGOÀI phạm vi, không cần liệt kê. B0xx (business owner) CHƯA có án debris quan sát được — NGOÀI
# phạm vi đợt này, thêm khi có án đầu tiên (đừng ôm trước — dispatch §2 "không thêm primitive
# ngoài yêu cầu").
DEMO_CUSTOMER_REGEX = "^C0[0-9]+$"  # Postgres ~ operator — khách demo/bench = MỌI C0xx

# Golden = tập id assessment ĐÚNG theo owner, CHỤP bằng cách lọc `created_at < GOLDEN_CUTOFF`
# (mốc: mọi thứ TỪ 00:00Z 24/8 trở đi là debris đo lường — T18-3/T18-4/spot-rerun bắt đầu ngày
# này; trạng thái curated/demo là của 19/7 trở về trước). Query CHẠY 1 LẦN lúc viết script (24/8,
# sau khi tester báo T18-4 xong hẳn — dữ liệu KHÔNG còn đổi lúc chụp), KẾT QUẢ dán TĨNH vào dict
# dưới — created_at chỉ là CÁCH CHỤP lúc viết, KHÔNG phải điều kiện chạy runtime (runtime vẫn so
# theo LIST ID tường minh, y hệt lý do cũ: id không hứa đơn điệu, list mới audit lại được bằng
# mắt). List RỖNG ([]) nghĩa là "khách này CHƯA có assessment cũ nào — mọi row xuất hiện sau đều
# là debris, xoá hết" (áp cho khách CHỈ xuất hiện debris 24/8, vd C002/C005/C009-debris/C016 —
# LƯU Ý C009 golden KHÔNG gồm #218, đó là debris T18-4, khác 5 row cũ 19/7).
#
# Regenerate khi có khách MỚI/assessment MỚI được XÁC NHẬN hợp lệ (người xác nhận, KHÔNG tự động
# hoá bước này CÓ CHỦ Ý): chạy
#   SELECT owner_id, array_agg(id ORDER BY id) FROM assessments
#   WHERE owner_id ~ '^C0[0-9]+$' AND owner_id NOT IN ('C013','C026')
#     AND created_at < '2026-08-24'
#   GROUP BY owner_id ORDER BY owner_id;
# rồi cập nhật TAY dict dưới, kèm ngày + lý do trong commit/DECISIONS.
GOLDEN_CUTOFF = "2026-08-24"  # chỉ để ghi chú/tài liệu — KHÔNG dùng trong SQL runtime, xem trên
GOLDEN_ASSESSMENT_IDS: dict[str, list[int]] = {
    "C001": [108, 109, 136, 180, 181],
    "C002": [],  # debris-only (#216, T18-4 24/8) — chưa từng có assessment trước đó
    "C004": [138, 139, 141, 144, 145, 149, 162, 170],
    "C005": [],  # debris-only (#217, T18-4 24/8 — cùng loại "182" chặn làn auto tầng-1)
    "C006": [],
    "C008": [],
    "C009": [152, 158, 163, 171, 175],  # KHÔNG gồm #218 (debris T18-4 24/8)
    "C012": [135, 137, 140, 142, 143, 160, 168],
    "C016": [],  # debris-only (#220, T18-4 isolation round 2, 24/8)
    "C017": [156, 159, 161, 165, 167, 169, 172, 176, 178, 179],
    "C018": [],
    "C019": [],
    "C021": [146, 148, 151, 177],
    "C022": [],
    "C027": [],  # BR-01-phanh-disburse (APPBENCH-BR01) — Legal ghi assessment MỚI mỗi lần re-run
    #             case (genuinely eligible qua COL08) — golden RỖNG là ĐÚNG (chưa từng có assessment
    #             hợp lệ trước 24/8, mọi row xuất hiện sau là kết quả 1 lần chạy case, cần dọn).
}


def _table_exists(conn: psycopg2.extensions.connection, table: str) -> bool:
    with conn.cursor() as cur:
        cur.execute("SELECT to_regclass(%s) IS NOT NULL", (f"public.{table}",))
        return bool(cur.fetchone()[0])


def reset_demo_assessments(conn: psycopg2.extensions.connection) -> None:
    """VIỆC 4: xoá assessment NGOÀI golden cho khách demo (KHÁM PHÁ ĐỘNG qua `DEMO_CUSTOMER_REGEX`
    — không phải danh sách tĩnh, xem docstring module) — dump TRƯỚC khi xoá (đảo được). Khách khớp
    quy tắc nhưng THIẾU khỏi `GOLDEN_ASSESSMENT_IDS` (dict thiếu key — KHÁC list rỗng, list rỗng
    nghĩa "biết chắc 0 row hợp lệ") → SKIP + log warning, KHÔNG xoá bừa ("không biết golden thì
    không đụng" — defensive dispatch, áp cho khách demo HOÀN TOÀN MỚI chưa từng curate). Bảng
    `assessments` không tồn tại (env lạ) → lỗi RÕ ngay, KHÔNG chạy nửa vời."""
    if not _table_exists(conn, "assessments"):
        raise RuntimeError(
            "Bảng 'assessments' không tồn tại trên DB này (DATABASE_URL trỏ sai env?) — "
            "KHÔNG chạy reset assessment. Kiểm DATABASE_URL rồi thử lại."
        )
    dump_rows: list[dict] = []
    with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        # KHÁM PHÁ ĐỘNG (không phải danh sách tĩnh) — mọi owner_id khớp DEMO_CUSTOMER_REGEX ĐANG
        # có ít nhất 1 assessment, trừ EXCLUDE_CUSTOMERS. Đây là điểm SỬA cốt lõi (architect lần
        # 3): khách MỚI dính debris (chưa từng có trong GOLDEN_ASSESSMENT_IDS) vẫn được PHÁT HIỆN
        # và báo SKIP tường minh — không còn "vá whitelist mỗi lần có debris mới" (whitelist giờ
        # là QUY TẮC, không phải danh sách phải nhớ cập nhật).
        cur.execute(
            "SELECT DISTINCT owner_id FROM assessments WHERE owner_id ~ %s ORDER BY owner_id",
            (DEMO_CUSTOMER_REGEX,),
        )
        candidates = [r["owner_id"] for r in cur.fetchall() if r["owner_id"] not in EXCLUDE_CUSTOMERS]
        for owner_id in candidates:
            if owner_id not in GOLDEN_ASSESSMENT_IDS:
                print(f"[reset-assessments] SKIP {owner_id}: khách demo MỚI (chưa khai golden) — không đụng")
                continue
            golden = set(GOLDEN_ASSESSMENT_IDS[owner_id])
            cur.execute(
                "SELECT id, owner_id, lane, loan_amount_vnd, loan_type, criteria_json, basis, created_at "
                "FROM assessments WHERE owner_id=%s",
                (owner_id,),
            )
            to_delete = [dict(r) for r in cur.fetchall() if r["id"] not in golden]
            if not to_delete:
                print(f"[reset-assessments] {owner_id}: 0 row ngoài golden — no-op")
                continue
            dump_rows.extend(to_delete)
            ids = [r["id"] for r in to_delete]
            cur.execute("DELETE FROM assessments WHERE id = ANY(%s)", (ids,))
            print(f"[reset-assessments] {owner_id}: xoá {len(ids)} row ngoài golden (id={ids})")
    if dump_rows:
        SCRATCHPAD_DIR.mkdir(parents=True, exist_ok=True)
        ts = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        dump_path = SCRATCHPAD_DIR / f"reset_assessments_{ts}.json"
        dump_path.write_text(json.dumps(dump_rows, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
        print(f"[reset-assessments] dump {len(dump_rows)} row TRƯỚC-khi-xoá -> {dump_path}")
    else:
        print("[reset-assessments] xong — 0 row ngoài golden trên toàn bộ whitelist.")


def reset_fixture(conn: psycopg2.extensions.connection, app_id: str, fields: dict) -> None:
    """1 fixture: xoá disbursement/approval cũ (nếu có) rồi upsert application về cấu hình gốc.
    `payload->>'application_id'` (không phải LIKE text) — khớp CHÍNH XÁC key JSON `ops_disburse`
    dùng (gated.py), tránh xoá nhầm phiếu của application KHÁC có id là chuỗi con trùng ngẫu nhiên."""
    with conn.cursor() as cur:
        cur.execute("DELETE FROM disbursements WHERE application_id=%s", (app_id,))
        cur.execute("DELETE FROM approvals WHERE payload->>'application_id'=%s", (app_id,))
        cur.execute(
            "INSERT INTO applications "
            "(id, owner_id, product_id, loan_amount_vnd, loan_type, collateral_id, status, "
            "credit_ok, legal_ok, human_approval, created_at) "
            "VALUES (%(id)s,%(owner_id)s,%(product_id)s,%(loan_amount_vnd)s,%(loan_type)s,"
            "%(collateral_id)s,%(status)s,%(credit_ok)s,%(legal_ok)s,%(human_approval)s, now()::text) "
            "ON CONFLICT (id) DO UPDATE SET "
            "owner_id=EXCLUDED.owner_id, product_id=EXCLUDED.product_id, "
            "loan_amount_vnd=EXCLUDED.loan_amount_vnd, loan_type=EXCLUDED.loan_type, "
            "collateral_id=EXCLUDED.collateral_id, status=EXCLUDED.status, "
            "credit_ok=EXCLUDED.credit_ok, legal_ok=EXCLUDED.legal_ok, "
            "human_approval=EXCLUDED.human_approval",
            {"collateral_id": None, "id": app_id, **fields},
        )


def main() -> None:
    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = True
    try:
        for app_id, fields in FIXTURES.items():
            reset_fixture(conn, app_id, fields)
            print(
                f"[reset] {app_id} -> ready_to_disburse "
                f"(owner={fields['owner_id']}, amount={fields['loan_amount_vnd']:,} VND)"
            )
        reset_demo_assessments(conn)
    finally:
        conn.close()
    print(
        f"[reset] xong {len(FIXTURES)} fixture + assessment {len(GOLDEN_ASSESSMENT_IDS)} khách demo đã curate "
        "(khách C0xx mới dính debris → xem dòng SKIP phía trên) — an toàn re-run bench."
    )


if __name__ == "__main__":
    main()
