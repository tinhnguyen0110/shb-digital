"""Verdict-aware disburse decision (T7-3, D-52/D-56) — ĐỌC sổ assessments → MA TRẬN 3 TẦNG.

Tách khỏi gated.py (chuẩn PROD ≤400 LOC + "query verdict = helper riêng"). gated._gated_txn gọi
`disburse_decision(conn, args)` ở nhánh 4a thay điều kiện auto cũ — cấu trúc phanh (4-step tx +
advisory lock) KHÔNG đổi, CHỈ điều kiện auto thành verdict-aware.

BACKWARD KEY: assessments RỖNG/không-verdict → hành vi Y HỆT T5-2' cũ (tầng-1 auto, tầng-2/3 người).
"""

from __future__ import annotations

import datetime as dt
import logging
from typing import Any

import psycopg2
import psycopg2.extras

from app.db.config import DATABASE_URL

log = logging.getLogger("orch.verdict")

# Ngưỡng dưới (T5-2' D-52): amount < mức này → tầng 1 (auto có kiểm soát). Đảo được (đổi số).
AUTO_APPROVE_THRESHOLD = 500_000_000  # VND
_AUTO_MAX_FALLBACK = 2_000_000_000.0  # assumptions.auto_approve_max_vnd thiếu → fallback 2e9


def auto_approve_max(conn: Any) -> float:
    """Ngưỡng trên tầng-2 = assumptions.auto_approve_max_vnd (2e9). Thiếu/lỗi → fallback 2e9
    (KHÔNG nới auto ngoài ý định). conn = gated conn (SELECT read-only, cùng tx an toàn)."""
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT value FROM assumptions WHERE key='auto_approve_max_vnd'")
            row = cur.fetchone()
            if row and row[0] is not None:
                return float(row[0])
    except (psycopg2.Error, TypeError, ValueError) as e:
        log.warning("đọc auto_approve_max_vnd lỗi (fallback 2e9): %s", e)
    return _AUTO_MAX_FALLBACK


def latest_verdict(loan_id: str | None = None, application_id: str | None = None) -> dict[str, Any] | None:
    """Assessment MỚI NHẤT theo owner → {id, lane, loan_amount_vnd, loan_type, created_at,
    disburse_loan_type} hoặc None (không loan/app/owner/assessment/DB lỗi). `created_at` (TEXT
    ISO8601, cột thật assessments — xem T21-0) dùng để tính TUỔI verdict cho `reason` hiển-thị-
    thôi (app/orch/verdict.py._assessment_age_days) — KHÔNG dùng để chặn (staleness = khẩu vị rủi
    ro, D-96/D-98 note vẫn giữ nguyên: verdict cũ bao lâu vẫn PHỦ ĐƯỢC nếu đạt điều kiện số tiền/type).

    D-90 (bug MA TRẬN 3 TẦNG chết lặng lẽ với ops_disburse): resolve owner_id qua HAI đường —
    `loan_id` (loans.owner_id, đường `disburse` cũ, giữ NGUYÊN tương thích ngược — positional
    call cũ `latest_verdict("L007")` vẫn map đúng tham số này) HOẶC `application_id`
    (applications.owner_id, đường `ops_disburse` LAB port T12-3). Đúng 1 trong 2 nên có; cả 2
    rỗng/không tìm thấy owner → None. Assessment mới nhất theo owner — SEMANTICS KHÔNG ĐỔI, chỉ
    thêm đường resolve owner thứ hai (SPEC: assessments vẫn match theo owner, không theo hồ sơ).

    D-98 (bịt fail-open tầng-2 — team-lead decide-and-log, sếp override được): TRƯỚC ĐÂY verdict
    KHÔNG đối chiếu số tiền/loại vay của CHÍNH ca đang giải ngân — 1 assessment XANH cho khoản
    300tr có thể mở AUTO cho khoản 1.8 tỷ (cùng owner, verdict cũ nào cũng "xanh" như nhau, bất kể
    ca đó thẩm định số tiền gì). Trả THÊM `loan_amount_vnd`/`loan_type` (assessments — LAB đã ghi
    sẵn 2 cột này, KHÔNG migration) để `disburse_decision` đối chiếu PHỦ ĐỦ số tiền đang giải ngân.
    `disburse_loan_type` = loại vay của CHÍNH hồ sơ đang giải ngân (applications.loan_type — CHỈ
    biết khi dùng `application_id`; đường `loan_id` → `loans` KHÔNG có cột loại vay → None/không
    xác định, `disburse_decision` BỎ QUA so-type ở nhánh đó, KHÔNG chặn oan — "phía nào không xác
    định được thì bỏ qua điều kiện type".

    D-59 (T7-3): assessments GHI 'lane' KHÔNG ghi 'decision' (LAB legal.py:337 chỉ INSERT lane —
    T7-2 byte-identical, KHÔNG được thêm cột decision = phá N1). decision suy từ lane + tầng số
    tiền disburse (xem disburse_decision).

    CONN RIÊNG ngắn (advisor T7-3): đọc verdict trên conn TÁCH khỏi gated tx — đọc lỗi trên conn
    gated thì tx bị abort → INSERT phiếu-người sau đó nổ InFailedSqlTransaction, phá đúng nhánh
    'DB lỗi → về người'. assessments = data commit độc lập, không thuộc write-set disburse. Match
    theo owner mới-nhất (known-limitation CÒN LẠI, D-98/T21-0: KHÔNG có điều kiện TUỔI assessment
    — verdict cũ bao lâu vẫn dùng được nếu phủ đủ tiền/type; T21-0 CHỈ thêm HIỂN THỊ tuổi trong
    `reason` phiếu-người (decide-and-log NHẸ) — KHÔNG chặn theo tuổi, đó vẫn là khẩu vị rủi ro chờ
    sếp chốt riêng)."""
    if not loan_id and not application_id:
        return None
    conn = None
    try:
        conn = psycopg2.connect(DATABASE_URL)
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            owner_id = None
            disburse_loan_type = None
            if loan_id:
                cur.execute("SELECT owner_id FROM loans WHERE loan_id=%s", (loan_id,))
                lrow = cur.fetchone()
                owner_id = lrow["owner_id"] if lrow else None
            if not owner_id and application_id:
                cur.execute("SELECT owner_id, loan_type FROM applications WHERE id=%s", (application_id,))
                arow = cur.fetchone()
                if arow:
                    owner_id = arow["owner_id"]
                    disburse_loan_type = arow["loan_type"]
            if not owner_id:
                return None
            cur.execute(
                "SELECT id, lane, loan_amount_vnd, loan_type, created_at FROM assessments WHERE owner_id=%s "
                "ORDER BY created_at DESC, id DESC LIMIT 1",
                (owner_id,),
            )
            arow = cur.fetchone()
            if not arow:
                return None
            result = dict(arow)
            result["disburse_loan_type"] = disburse_loan_type
            return result
    except psycopg2.Error as e:
        log.warning("đọc verdict assessment lỗi loan=%s app=%s (coi như không verdict): %s", loan_id, application_id, e)
        return None
    finally:
        if conn is not None:
            conn.close()


def _verdict_covers_amount(verdict: dict[str, Any] | None, amount: float) -> bool:
    """D-98: verdict CÓ đủ tư cách mở AUTO cho CA đang giải ngân này không (số tiền + type) —
    KHÔNG liên quan lane (caller đã kiểm lane=green riêng). None/thiếu loan_amount_vnd/amount vượt
    → False (fail-closed, giữ default 'human'). loan_type: chỉ chặn khi CẢ HAI phía cùng xác định
    mà lệch nhau — phía nào None (đường loan_id không có cột type) → bỏ qua, không chặn oan."""
    if not verdict:
        return False
    v_amount = verdict.get("loan_amount_vnd")
    if v_amount is None:
        return False
    try:
        v_amount = float(v_amount)
    except (TypeError, ValueError):
        return False
    if amount > v_amount:
        return False
    v_type = verdict.get("loan_type")
    d_type = verdict.get("disburse_loan_type")
    if v_type and d_type and v_type != d_type:
        return False
    return True


def _assessment_age_days(verdict: dict[str, Any] | None) -> int | None:
    """Số ngày từ lúc assessment tạo tới hiện tại (T21-0, D-96 "nút cổ chai mù" — CHỈ hiển thị,
    KHÔNG chặn — xem note latest_verdict). None nếu verdict rỗng / thiếu created_at / không parse
    được (assessments.created_at là TEXT ISO8601 — LAB ghi, không phải cột app tạo, có thể lệch
    định dạng ở ca hiếm — fail-closed về None, KHÔNG raise, reason vẫn hiển thị được thiếu tuổi)."""
    if not verdict:
        return None
    created_raw = verdict.get("created_at")
    if not created_raw:
        return None
    try:
        created = dt.datetime.fromisoformat(str(created_raw))
        if created.tzinfo is None:
            created = created.replace(tzinfo=dt.UTC)
        return max(0, (dt.datetime.now(dt.UTC) - created).days)
    except (ValueError, TypeError):
        return None


def _age_suffix(verdict: dict[str, Any] | None) -> str:
    """ " — N ngày trước" nếu tính được tuổi, rỗng nếu không — nối thẳng vào reason (T21-0)."""
    age = _assessment_age_days(verdict)
    return f" — {age} ngày trước" if age is not None else ""


def _fmt_vnd(amount: Any) -> str | None:
    """Format số tiền dạng '1,234,567 VND' (khớp convention CÓ SẴN trong file — {:,} VND, xem
    reason tầng-1 auto phía dưới). None/không parse được → None (caller tự quyết bỏ qua)."""
    try:
        return f"{int(float(amount)):,} VND"
    except (TypeError, ValueError):
        return None


def _tier1_human_reason(verdict: dict[str, Any] | None) -> str:
    """Reason cho nhánh tầng-1 bị chặn bởi verdict xấu (lane=red) — T21-0 D-96."""
    if not verdict:  # không lý-thuyết-xảy-ra (bad chỉ True khi verdict tồn tại — xem disburse_decision)
        return "Chặn bởi assessment lane=red"
    amount_str = _fmt_vnd(verdict.get("loan_amount_vnd"))
    amount_part = f", thẩm định cho ca {amount_str}" if amount_str else ""
    return f"Chặn bởi assessment #{verdict['id']} lane=red{amount_part}{_age_suffix(verdict)}"


def _tier2_human_reason(verdict: dict[str, Any] | None, amount: float) -> str:
    """Reason cho nhánh tầng-2 KHÔNG đủ điều kiện auto — 3 kịch bản (T21-0 D-96):
    không có verdict nào · verdict có nhưng lane≠green · verdict green nhưng KHÔNG phủ đủ ca
    (amount/type — xem _verdict_covers_amount)."""
    if not verdict:
        return "Chưa có thẩm định"
    lane = verdict.get("lane")
    if lane != "green":
        v_amount_str = _fmt_vnd(verdict.get("loan_amount_vnd"))
        amount_part = f", thẩm định cho ca {v_amount_str}" if v_amount_str else ""
        return f"Chặn bởi assessment #{verdict['id']} lane={lane}{amount_part}{_age_suffix(verdict)}"
    v_amount_str = _fmt_vnd(verdict.get("loan_amount_vnd")) or "không rõ số tiền"
    cur_amount_str = _fmt_vnd(amount) or f"{amount!r}"
    age = _age_suffix(verdict)
    return f"Verdict không phủ đủ: assessment #{verdict['id']} cho {v_amount_str}, ca này {cur_amount_str}{age}"


def disburse_decision(conn: Any, args: dict[str, Any]) -> tuple[str, str | None]:
    """MA TRẬN 3 TẦNG (D-52/D-56) — trả ('auto', reason) hoặc ('human', reason).

    T21-0 (D-96 "nút cổ chai mù"): MỌI nhánh 'human' giờ mang `reason` NGẮN CÓ SỐ (assessment id +
    lane/số tiền + tuổi khi tính được) thay vì None — người duyệt đọc phiếu biết NGAY vì sao cần
    họ, không phải tự tra lại. CHỈ hiển thị (gated._branch_human ghi vào cột `reason` có sẵn của
    approvals) — KHÔNG đổi ĐIỀU KIỆN human/auto nào (staleness vẫn KHÔNG chặn, xem latest_verdict).

    - Tầng 1 (amount < AUTO_APPROVE_THRESHOLD): auto NHƯ CŨ, TRỪ KHI verdict xấu (lane=red HOẶC
      decision=reject_recommended) → thắt về người (có bằng chứng xấu).
    - Tầng 2 (THRESHOLD ≤ amount ≤ auto_max): auto CHỈ KHI verdict lane=green VÀ
      decision=auto_approve_eligible **VÀ verdict PHỦ ĐỦ ca đang giải ngân** (D-98 — xem dưới);
      else người (pain D-52 — hồ sơ XANH agent tự duyệt).
    - Tầng 3 (amount > auto_max): LUÔN người.
    assessments RỖNG/không-verdict → Y HỆT T5-2' cũ. amount thiếu/không parse → ('human', None).

    D-90: nhận CẢ HAI hình dạng args — 2 tool gated dùng key KHÁC NHAU cho CÙNG khái niệm (`disburse`
    stub vỏ: amount/loan_id · `ops_disburse` LAB port: amount_vnd/application_id). Thiếu nhánh này
    trước đây khiến amount luôn None → parse lỗi → ('human', None) LẶNG LẼ cho MỌI ca ops_disburse,
    bất kể tầng — bug đã sống 1 tháng vì fail-closed nên "an toàn" (không mất tiền) nhưng giết
    100% tự động hoá của làn LAB. log.warning khi parse thất bại — trước đây câm hoàn toàn.

    D-98 (bịt fail-open tầng-2 — team-lead decide-and-log): tầng-2 auto TRƯỚC ĐÂY chỉ cần
    lane=green, KHÔNG đối chiếu verdict có PHỦ ĐƯỢC ca đang giải ngân không — assessment XANH cho
    300tr có thể mở AUTO cho 1.8 tỷ (cùng owner). Luật MỚI, CHỈ áp trong tầng-2 (tầng-1/3 KHÔNG
    đổi): verdict đủ tư cách auto ⟺ lane=green ∧ `loan_amount_vnd` KHÔNG NULL ∧ amount đang giải
    ngân ≤ `loan_amount_vnd` của verdict ∧ (loan_type 2 phía cùng xác định thì phải khớp — phía
    nào KHÔNG xác định được (đường loan_id, `loans` không có cột type) thì BỎ QUA điều kiện type,
    KHÔNG chặn oan). Không thoả bất kỳ điều nào → ('human', reason) như cũ VỀ ĐIỀU KIỆN (fail-closed,
    không đổi default) — CHỈ reason giờ có nội dung (T21-0). Staleness (tuổi assessment) vẫn CHỈ
    hiển thị trong reason, KHÔNG chặn — xem note trong `latest_verdict`."""
    amount_raw = args.get("amount")
    if amount_raw is None:
        amount_raw = args.get("amount_vnd")
    try:
        amount = float(amount_raw)
    except (TypeError, ValueError):
        log.warning(
            "disburse_decision: amount không parse được (amount=%r amount_vnd=%r) — về human (fail-closed)",
            args.get("amount"),
            args.get("amount_vnd"),
        )
        return ("human", "Số tiền không hợp lệ/không đọc được từ yêu cầu giải ngân")

    loan_id = args.get("loan_id")
    application_id = args.get("application_id")
    verdict = latest_verdict(loan_id, application_id) if (loan_id or application_id) else None
    lane = verdict.get("lane") if verdict else None
    # D-59: decision suy từ lane (LAB mapping xác định, không lưu cột decision — xem latest_verdict).
    # bad ⟺ lane=red: decision=reject_recommended ⟺ lane=red trong LAB (amount-independent).
    # green (trong nhánh tầng-2) ⟺ lane=green: decision=auto_approve_eligible ⟺ lane=green ∧
    # amount≤auto_max — mà tầng-2 ĐÃ gate amount≤auto_max. D-98: KHÔNG còn đủ — tầng-2 auto CÒN
    # đòi verdict PHỦ ĐỦ ca đang giải ngân (số tiền + type khi cả 2 phía xác định), xem _verdict_covers_amount.
    bad = lane == "red"

    if amount < AUTO_APPROVE_THRESHOLD:
        if bad:
            return ("human", _tier1_human_reason(verdict))  # thắt chặt: verdict xấu (red) chặn auto tầng-1
        return ("auto", f"Tự động duyệt theo rule: số tiền dưới ngưỡng {AUTO_APPROVE_THRESHOLD:,} VND")

    auto_max = auto_approve_max(conn)
    if amount <= auto_max:
        if lane == "green" and _verdict_covers_amount(verdict, amount):
            # tầng-2 ĐÃ gate amount≤auto_max → lane=green ⟺ auto_approve_eligible; D-98 thêm điều
            # kiện verdict PHỦ ĐỦ ca (số tiền + type nếu cả 2 phía xác định) mới đủ tư cách auto.
            return (
                "auto",
                f"Hồ sơ XANH — assessment #{verdict['id']} (lane green, auto_approve_eligible, "
                "phủ đủ số tiền/loại vay đang giải ngân)",
            )
        return ("human", _tier2_human_reason(verdict, amount))

    # tầng 3 — trên ngưỡng trên, LUÔN người (bất kể verdict — bất biến bench BR-01)
    return ("human", f"Tầng 3: {_fmt_vnd(amount) or amount} > trần auto {_fmt_vnd(auto_max) or auto_max}")
