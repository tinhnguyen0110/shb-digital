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

# ══ D-120 · BỘ NÚT CHÍNH SÁCH GIẢI NGÂN — CONFIG, KHÔNG HARDCODE (sếp chốt 24/8, T23-2) ══════════
# "Ngưỡng và làn là CHÍNH SÁCH, không phải hằng số kỹ thuật" — chính sách ngân hàng đổi theo quý/
# sản phẩm/chi nhánh; hardcode = buộc deploy mỗi lần nghiệp vụ đổi ý. 3 nút, đọc từ `assumptions`:
#   auto_approve_min_vnd  — cận DƯỚI tầng-1 (trước hardcode 500tr)     · thiếu/lỗi → 0
#   auto_approve_max_vnd  — cận TRÊN tầng-2 (đã có sẵn từ trước)       · thiếu/lỗi → 2e9
#   tier2_auto_enabled    — tầng-2 có được auto không                  · thiếu/lỗi/rác → false
#
# ── BẪY ① HAI CẬN FAIL NGƯỢC HƯỚNG (KHÔNG copy khuôn máy móc) ──
# Cận TRÊN đọc lỗi → lùi 2e9 (bounded, giữ nguyên hành vi cũ). Cận DƯỚI đọc lỗi → **0**, KHÔNG
# phải 500tr: fallback 500tr nghĩa là DB lỗi mà mọi ca <500tr vẫn auto = **fail-OPEN đội lốt
# fail-closed**. Về 0 thì không ca nào lọt tầng-1 khi ta không chắc chính sách là gì.
#
# ── BẪY ② assert 0 ≤ min ≤ max ──
# Hôm nay đúng vĩnh viễn vì là hằng; thành 2 row DB thì một cú UPDATE nhầm (min>max) làm tầng-2
# BIẾN MẤT IM LẶNG (mọi ca rơi thẳng tầng-3). Sai → log.warning + **human toàn bộ**, không đoán.
#
# ── BẪY ③ + RÀNG BUỘC CHỐNG-CỬA-HẬU cho `tier2_auto_enabled` ──
# Nút này KHÁC các nút khác: bật nó = **chấp nhận một rủi ro ĐÃ BIẾT**. Rủi ro cụ thể (tester repro
# sạch 24/8, `DSB03/RC-2026-100003` executed 0 người duyệt): `latest_verdict` khớp assessment theo
# **OWNER**, KHÔNG theo hồ sơ — nên **một assessment lane=green BẤT KỲ của owner mở AUTO cho MỌI
# application khác cùng owner**. Gốc: `legal_classify_profile` không nhận `application_id` THEO
# THIẾT KẾ — nó trả lời "khách X đủ điều kiện cho khoản vay HÌNH DẠNG Y không", không trả lời "hồ
# sơ Z có an toàn để giải ngân không". Đã thử 2 hướng vá, cả hai CHẾT bằng số/dữ kiện:
#   (a) neo verdict theo ca (`conv_id`): 84 conv có classify, 20 conv có disburse, **overlap = 0**
#       — thẩm định và giải ngân KHÔNG BAO GIỜ cùng ca → neo-theo-ca = tắt vĩnh viễn tầng-2.
#   (b) kiểm thêm `collateral_id`/`purpose_code`: repro của tester khớp MỌI CHIỀU (consumer/500tr/
#       collateral cùng NULL/purpose cùng không có) → thêm cột thì exploit VẪN CHẠY.
# → Mặc định **false**, và mặc định phải an toàn **kể cả khi `assumptions` trống trơn**.
# → Bật lên PHẢI ĐỂ LẠI VẾT: `reason` nhánh auto ghi rõ "tầng-2 auto đang BẬT theo cấu hình" + id
#   assessment (xem `_tier2_auto_reason`) — người đọc audit sau này thấy được chính sách lúc đó mở
#   tới đâu.
# → Tờ khai `/api/agent-surface` SINH TỪ 3 nút này (không câu tĩnh) — bật nút mà tờ khai nói y như
#   cũ là **tờ khai nói dối**; xem `app/mount/agent_surface.py::disburse_policy_claim`.
_AUTO_MIN_FALLBACK = 0.0  # BẪY ① — fail-CLOSED (KHÔNG 500tr, xem trên)
_AUTO_MAX_FALLBACK = 2_000_000_000.0  # BẪY ① — bounded, giữ hành vi cũ
_TIER2_AUTO_ENABLED_FALLBACK = False  # BẪY ③ — fail-closed tuyệt đối

# Giá trị chính sách MẶC ĐỊNH (dùng khi seed `assumptions`, và làm mốc đọc-hiểu). KHÔNG phải nguồn
# sự thật lúc chạy — nguồn sự thật là bảng `assumptions`. Giữ tên cũ `AUTO_APPROVE_THRESHOLD` để
# import cũ không gãy (tests/bench), nhưng nó CHỈ còn là DEFAULT, không phải ngưỡng đang áp dụng.
AUTO_APPROVE_THRESHOLD = 500_000_000  # VND — default cho `auto_approve_min_vnd`

# T25-6b (D): điều kiện LOẠI VAY có được áp hay không — giá trị máy-đọc, đi kèm mọi verdict.
# `skipped_no_source` KHÔNG phải lỗi: nó là sự thật về dữ liệu (đường `loan_id` không có nguồn
# loại vay). Nhưng nó phải HIỆN HÌNH và ĐẾM ĐƯỢC, không được im lặng — xem
# `sprints/proposal_loan_type_t25_6.md`.
TYPE_CHECK_ENFORCED = "enforced"
TYPE_CHECK_SKIPPED = "skipped_no_source"

_TRUE_WORDS = {"true", "1", "yes", "y", "on", "t"}
_FALSE_WORDS = {"false", "0", "no", "n", "off", "f", ""}


def _assumption_raw(conn: Any, key: str) -> str | None:
    """Đọc 1 nút chính sách từ `assumptions`. None ⟺ thiếu row/value NULL/DB lỗi — caller tự quyết
    fallback (mỗi nút fail về hướng KHÁC nhau, xem BẪY ①/③ — nên KHÔNG gộp fallback vào đây)."""
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT value FROM assumptions WHERE key=%s", (key,))
            row = cur.fetchone()
            return None if not row or row[0] is None else str(row[0])
    except psycopg2.Error as e:
        log.warning("đọc assumptions[%s] lỗi (dùng fallback fail-closed của nút đó): %s", key, e)
        return None


def auto_approve_min(conn: Any) -> float:
    """Cận DƯỚI tầng-1 = `assumptions.auto_approve_min_vnd`. Thiếu/lỗi/không parse → **0**
    (BẪY ① — fail-CLOSED: không ca nào lọt tầng-1 khi không chắc chính sách). Âm cũng → 0."""
    raw = _assumption_raw(conn, "auto_approve_min_vnd")
    if raw is None:
        return _AUTO_MIN_FALLBACK
    try:
        val = float(raw)
    except (TypeError, ValueError):
        log.warning("auto_approve_min_vnd=%r không parse được → 0 (fail-closed)", raw)
        return _AUTO_MIN_FALLBACK
    if val < 0:
        log.warning("auto_approve_min_vnd=%r âm → 0 (fail-closed)", raw)
        return _AUTO_MIN_FALLBACK
    return val


def auto_approve_max(conn: Any) -> float:
    """Ngưỡng trên tầng-2 = assumptions.auto_approve_max_vnd (2e9). Thiếu/lỗi → fallback 2e9
    (BẪY ① — bounded, KHÔNG nới auto ngoài ý định). conn = gated conn (SELECT read-only, cùng tx
    an toàn). D-105/D-115: key này `roles/legal/functions.py::legal_classify_profile` CŨNG đọc —
    KHÔNG đổi ngữ nghĩa, chỉ đọc chung."""
    raw = _assumption_raw(conn, "auto_approve_max_vnd")
    if raw is None:
        return _AUTO_MAX_FALLBACK
    try:
        return float(raw)
    except (TypeError, ValueError) as e:
        log.warning("auto_approve_max_vnd=%r không parse được (fallback 2e9): %s", raw, e)
        return _AUTO_MAX_FALLBACK


def tier2_auto_enabled(conn: Any) -> bool:
    """`assumptions.tier2_auto_enabled` → bool. Thiếu/lỗi/**giá trị rác** → **False** (BẪY ③,
    fail-closed tuyệt đối — nút nguy nhất trong 3). CHỈ nhận từ điển hữu hạn (`true/1/yes/y/on/t`
    vs `false/0/no/n/off/f`/rỗng); chuỗi lạ ("maybe", "TRUE-ish") → False + log.warning, KHÔNG
    dùng `bool(str)` (mọi chuỗi khác rỗng đều truthy → "false" hoá ra True = thảm hoạ)."""
    raw = _assumption_raw(conn, "tier2_auto_enabled")
    if raw is None:
        return _TIER2_AUTO_ENABLED_FALLBACK
    norm = raw.strip().lower()
    if norm in _TRUE_WORDS:
        return True
    if norm in _FALSE_WORDS:
        return False
    log.warning("tier2_auto_enabled=%r không hiểu được → False (fail-closed)", raw)
    return _TIER2_AUTO_ENABLED_FALLBACK


def policy_snapshot(conn: Any) -> dict[str, Any]:
    """3 nút + kết quả kiểm BẪY ② trong MỘT lần đọc — dùng bởi `disburse_decision` (cổng tiền) LẪN
    `agent_surface.disburse_policy_claim` (tờ khai) để **hai nơi không bao giờ nói lệch nhau về
    chính sách đang áp dụng**. `bounds_ok=False` ⟺ vi phạm `0 ≤ min ≤ max` → caller PHẢI về human
    toàn bộ (không đoán bên nào đúng)."""
    lo = auto_approve_min(conn)
    hi = auto_approve_max(conn)
    bounds_ok = 0 <= lo <= hi
    if not bounds_ok:
        log.warning("BẪY ②: assumptions vi phạm 0 ≤ min ≤ max (min=%r max=%r) → HUMAN toàn bộ, không đoán", lo, hi)
    return {
        "auto_approve_min_vnd": lo,
        "auto_approve_max_vnd": hi,
        "tier2_auto_enabled": tier2_auto_enabled(conn),
        "bounds_ok": bounds_ok,
    }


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
            # T25-6b phương án E: tra `applications` khi CÓ `application_id` — KHÔNG phụ thuộc việc
            # `loan_id` đã resolve owner hay chưa. Trước đây điều kiện là `if not owner_id and
            # application_id`, nên khi caller đưa CẢ HAI id thì `disburse_loan_type` vẫn None **dù
            # loại vay đang nằm sẵn trong tầm tay** → điều kiện type bị bỏ qua trong khi mọi người
            # tưởng đã kiểm. Hôm nay 0 phiếu thật gửi cả hai id (đo 24/8: 61 chỉ loan_id, 12 chỉ
            # application_id) nên đây là THẮT CHẶT thuần, 0 đổi hành vi hiện hữu — vá lúc rẻ.
            if application_id:
                cur.execute("SELECT owner_id, loan_type FROM applications WHERE id=%s", (application_id,))
                arow = cur.fetchone()
                if arow:
                    owner_id = owner_id or arow["owner_id"]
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
            # T25-6b phương án D (proposal_loan_type_t25_6.md): điều kiện loại vay CÓ được áp hay
            # KHÔNG phải hiện hình, không để người đọc suy ra từ việc ca này đi đường id nào.
            # `enforced` ⟺ đúng điều kiện `_verdict_covers_amount` thật sự so type (cả hai phía xác
            # định). Vì sao cần: đường `loan_id` (84% phiếu thật) KHÔNG có nguồn loại vay — `loans`
            # thiếu cột và LAB seed cũng không có dữ liệu đó, nên bịa cột ra chỉ phủ 27% mà nhìn
            # như phủ hết. Chưa siết được thì ít nhất phải NÓI RA là chưa siết, và đếm được.
            both_sides_known = bool(arow.get("loan_type")) and bool(disburse_loan_type)
            result["type_check"] = TYPE_CHECK_ENFORCED if both_sides_known else TYPE_CHECK_SKIPPED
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


def _tier2_auto_reason(verdict: dict[str, Any]) -> str:
    """Reason nhánh tầng-2 AUTO — RÀNG BUỘC #2 (sếp/team-lead chốt 24/8): bật `tier2_auto_enabled`
    là chấp nhận rủi ro đã biết, nên mỗi lần nó THẬT SỰ mở cổng phải để lại VẾT trong
    `approvals.reason`: nói rõ auto tầng-2 đang BẬT THEO CẤU HÌNH (không phải hành vi mặc định) +
    id assessment đã dùng. Người đọc audit sau này thấy được chính sách lúc đó mở tới đâu, không
    phải tự suy từ ngày tháng.

    T25-6b (D): câu cũ nói "phủ đủ số tiền/**loại vay** đang giải ngân" cho MỌI ca — nhưng điều
    kiện loại vay chỉ được áp khi cả hai phía xác định, và đường `loan_id` (84% phiếu thật) KHÔNG
    có nguồn loại vay. Tức phiếu tự khẳng định đã đối chiếu một thứ nó KHÔNG đối chiếu — đúng họ
    lỗi H1 đã sửa ở tờ khai khách (D-129) và tờ khai admin (D-139), lần này nằm trong VẾT KIỂM
    TOÁN, chỗ nặng nhất. Giờ câu chữ bám `type_check` thật."""
    if verdict.get("type_check") == TYPE_CHECK_ENFORCED:
        covers = "phủ đủ số tiền VÀ đúng loại vay đang giải ngân"
    else:
        covers = (
            "phủ đủ số tiền đang giải ngân; KHÔNG đối chiếu được loại vay (đường giải ngân này không có nguồn loại vay)"
        )
    return (
        f"Hồ sơ XANH — assessment #{verdict['id']} (lane green, auto_approve_eligible, {covers}). "
        f"TỰ ĐỘNG TẦNG-2 ĐANG BẬT theo cấu hình "
        f"(assumptions.tier2_auto_enabled=true){_age_suffix(verdict)}"
    )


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

    # 3 nút chính sách + kiểm BẪY ② — đọc MỘT lần, dùng chung cả 3 tầng (không đọc rải rác mỗi
    # tầng một kiểu → không thể lệch nhau giữa các nhánh trong CÙNG một quyết định).
    policy = policy_snapshot(conn)
    if not policy["bounds_ok"]:
        # BẪY ②: min>max (hoặc min<0) — tầng-2 sẽ BIẾN MẤT im lặng nếu cứ chạy tiếp. Về human TOÀN
        # BỘ, KHÔNG đoán cận nào đúng. log.warning đã phát ở policy_snapshot.
        return (
            "human",
            f"Cấu hình ngưỡng duyệt không hợp lệ (min={_fmt_vnd(policy['auto_approve_min_vnd'])}, "
            f"max={_fmt_vnd(policy['auto_approve_max_vnd'])}) — chuyển người duyệt toàn bộ",
        )
    auto_min = policy["auto_approve_min_vnd"]
    auto_max = policy["auto_approve_max_vnd"]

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

    if amount < auto_min:
        if bad:
            return ("human", _tier1_human_reason(verdict))  # thắt chặt: verdict xấu (red) chặn auto tầng-1
        return ("auto", f"Tự động duyệt theo rule: số tiền dưới ngưỡng {_fmt_vnd(auto_min) or auto_min}")

    if amount <= auto_max:
        if not policy["tier2_auto_enabled"]:
            # BẪY ③ — mặc định của nút này là false; xem khối comment bộ-nút đầu file cho rủi ro
            # cụ thể mà việc bật nó chấp nhận (repro DSB03/RC-2026-100003).
            return (
                "human",
                "Tầng 2 cần người duyệt: tự động tầng-2 đang TẮT theo cấu hình (assumptions.tier2_auto_enabled)",
            )
        if lane == "green" and _verdict_covers_amount(verdict, amount):
            # tầng-2 ĐÃ gate amount≤auto_max → lane=green ⟺ auto_approve_eligible; D-98 thêm điều
            # kiện verdict PHỦ ĐỦ ca (số tiền + type nếu cả 2 phía xác định) mới đủ tư cách auto.
            return ("auto", _tier2_auto_reason(verdict))
        return ("human", _tier2_human_reason(verdict, amount))

    # tầng 3 — trên ngưỡng trên, LUÔN người (bất kể verdict — bất biến bench BR-01)
    return ("human", f"Tầng 3: {_fmt_vnd(amount) or amount} > trần auto {_fmt_vnd(auto_max) or auto_max}")
