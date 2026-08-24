"""[BACKEND] Test T7-3 — MA TRẬN 3 TẦNG verdict-aware wire assessments vào phanh disburse (D-52/D-56).

- disburse_decision unit (3 tầng × verdict) — auto/human đúng ma trận.
- BACKWARD KEY: assessments RỖNG → hành vi Y HỆT (L006<500tr auto · L007≥500tr người).
- Seed assessment green → tầng-2 auto (reason dẫn #id) · red → chặn tầng-1 · yellow → người.
- Boundary chính xác: 500tr → tầng 2, 2e9 → tầng 2, 2e9+1 → tầng 3.
- DB-error path (conn riêng — không poison gated tx) không crash.
- Rider reset_demo wipe conversation dirs (giữ CONV_ROOT).

Verdict đọc conn RIÊNG (không cùng gated tx) — DB lỗi verdict KHÔNG abort tx phiếu-người.
"""

from __future__ import annotations

from datetime import UTC

import psycopg2

from app.db.config import DATABASE_URL
from app.orch.verdict import AUTO_APPROVE_THRESHOLD, disburse_decision, latest_verdict

from .conftest import requires_db, requires_test_db

# ── helpers ──────────────────────────────────────────────────────────────────


def _now_iso() -> str:
    """created_at ĐÚNG format LAB (_now isoformat 'T' separator) — KHÔNG dùng now()::text (space
    separator sort lexical SAI: ' '(0x20) < 'T'(0x54) → space-row luôn cũ hơn T-row bất kể giờ
    thật). Prod mọi row qua LAB _now() nên nhất quán; test phải khớp format để ORDER BY đúng."""
    from datetime import datetime

    return datetime.now(UTC).isoformat(timespec="seconds")


def _seed_assessment(owner_id: str, lane: str, loan_amount_vnd: int = 300_000_000, loan_type: str | None = None) -> int:
    """Seed 1 assessment (D-59: KHÔNG có cột decision, LAB suy từ lane). D-98: loan_amount_vnd/
    loan_type nay tham số hoá (mặc định 300tr, khớp hành vi cũ cho test tầng-1) — test tầng-2
    green PHẢI truyền loan_amount_vnd ĐỦ PHỦ số tiền disburse, nếu không _verdict_covers_amount
    (verdict.py) sẽ đúng-tình chặn về human (đó CHÍNH LÀ hành vi D-98 sửa)."""
    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = True
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO assessments(owner_id, lane, loan_amount_vnd, loan_type, created_at) "
                "VALUES(%s,%s,%s,%s,%s) RETURNING id",
                (owner_id, lane, loan_amount_vnd, loan_type, _now_iso()),
            )
            return cur.fetchone()[0]
    finally:
        conn.close()


def _rm_assessments(owner_id: str) -> None:
    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = True
    with conn.cursor() as cur:
        cur.execute("DELETE FROM assessments WHERE owner_id=%s", (owner_id,))
    conn.close()


def _owner_of(loan_id: str) -> str:
    conn = psycopg2.connect(DATABASE_URL)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT owner_id FROM loans WHERE loan_id=%s", (loan_id,))
            return cur.fetchone()[0]
    finally:
        conn.close()


def _owner_of_app(application_id: str) -> str:
    """D-90: owner qua applications (đường ops_disburse — khác _owner_of qua loans)."""
    conn = psycopg2.connect(DATABASE_URL)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT owner_id FROM applications WHERE id=%s", (application_id,))
            return cur.fetchone()[0]
    finally:
        conn.close()


class _FakeConn:
    """conn giả cho disburse_decision — auto_approve_max đọc assumptions; trả 2e9 để test tầng."""

    class _Cur:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def execute(self, *a):
            self._done = True

        def fetchone(self):
            return ("2000000000",)  # auto_approve_max_vnd = 2e9

    def cursor(self, *a, **k):
        return self._Cur()


# ── 1. disburse_decision unit — 3 tầng × verdict (không cần loan lookup: dùng amount + conn giả) ──


def test_tier1_no_verdict_auto():
    """Tầng 1 (amount < 500tr) không verdict → auto (như T5-2' cũ)."""
    d, reason = disburse_decision(_FakeConn(), {"loan_id": "NOEXIST_LOAN_T73", "amount": 300_000_000})
    assert d == "auto"
    assert "ngưỡng" in reason  # reason cũ byte-identical (test cũ assert 'ngưỡng')


def test_tier3_above_max_always_human():
    """Tầng 3 (amount > 2e9) → luôn người, bất kể (không loan → no verdict).

    T21-0 (D-96): reason KHÔNG còn None — mang số tiền + trần auto."""
    d, reason = disburse_decision(_FakeConn(), {"loan_id": "NOEXIST_LOAN_T73", "amount": 2_000_000_001})
    assert d == "human"
    assert reason is not None and "Tầng 3" in reason and "2,000,000,001" in reason and "2,000,000,000" in reason


def test_tier2_no_verdict_human():
    """Tầng 2 (500tr ≤ amount ≤ 2e9) không verdict → người (pain D-52: cần XANH mới auto)."""
    d, _ = disburse_decision(_FakeConn(), {"loan_id": "NOEXIST_LOAN_T73", "amount": 700_000_000})
    assert d == "human"


def test_amount_missing_human():
    """amount thiếu/không parse → người (an toàn, không auto oan)."""
    assert disburse_decision(_FakeConn(), {"loan_id": "X"})[0] == "human"
    assert disburse_decision(_FakeConn(), {"loan_id": "X", "amount": "abc"})[0] == "human"


def test_boundary_500tr_is_tier2():
    """amount == 500tr (ngưỡng dưới) → tầng 2 (không < threshold) → người khi không verdict."""
    d, _ = disburse_decision(_FakeConn(), {"loan_id": "NOEXIST_LOAN_T73", "amount": AUTO_APPROVE_THRESHOLD})
    assert d == "human"  # == threshold KHÔNG < threshold → tầng 2


def test_boundary_2e9_is_tier2_not_tier3():
    """amount == 2e9 (ngưỡng trên) → tầng 2 (≤ max), KHÔNG tầng 3."""
    d, _ = disburse_decision(_FakeConn(), {"loan_id": "NOEXIST_LOAN_T73", "amount": 2_000_000_000})
    assert d == "human"  # tầng 2 no-verdict → người (không crash sang tầng 3 logic)


def test_boundary_2e9_plus_1_is_tier3():
    """amount == 2e9+1 → tầng 3 → người. T21-0: reason không còn None."""
    d, r = disburse_decision(_FakeConn(), {"loan_id": "NOEXIST_LOAN_T73", "amount": 2_000_000_001})
    assert d == "human" and r is not None and "Tầng 3" in r


# ── 2. verdict-aware trên loan THẬT (requires_db) ────────────────────────────


@requires_test_db  # GHI assessments → chỉ test-db (siết architect)
def test_tier2_green_verdict_auto_reason_id():
    """Owner L007 có assessment GREEN/auto_eligible, verdict PHỦ ĐỦ 700tr (D-98) → tầng-2 AUTO +
    reason dẫn #id."""
    owner = _owner_of("L007")
    aid = _seed_assessment(owner, "green", loan_amount_vnd=700_000_000)
    try:
        d, reason = disburse_decision(_FakeConn(), {"loan_id": "L007", "amount": 700_000_000})
        assert d == "auto"
        assert f"#{aid}" in reason and "XANH" in reason
    finally:
        _rm_assessments(owner)


@requires_test_db  # GHI assessments → chỉ test-db (siết architect)
def test_tier2_green_but_above_max_human():
    """Green NHƯNG amount > 2e9 → tầng 3 → người (green không cứu tầng 3)."""
    owner = _owner_of("L007")
    _seed_assessment(owner, "green")
    try:
        d, _ = disburse_decision(_FakeConn(), {"loan_id": "L007", "amount": 3_000_000_000})
        assert d == "human"
    finally:
        _rm_assessments(owner)


@requires_test_db  # GHI assessments → chỉ test-db (siết architect)
def test_tier1_red_verdict_blocks_auto():
    """Tầng 1 (300tr) NHƯNG verdict RED → chặn auto → người (thắt chặt có bằng chứng xấu)."""
    owner = _owner_of("L006")
    _seed_assessment(owner, "red")
    try:
        d, _ = disburse_decision(_FakeConn(), {"loan_id": "L006", "amount": 300_000_000})
        assert d == "human"  # red chặn auto tầng-1
    finally:
        _rm_assessments(owner)


@requires_test_db  # GHI assessments → chỉ test-db (siết architect)
def test_tier1_yellow_verdict_does_not_block_auto():
    """D-59: Tầng 1 verdict YELLOW → KHÔNG chặn auto (chỉ RED chặn — bad ⟺ lane=red).

    LAB: decision=reject_recommended CHỈ đi cùng lane=red (không có yellow+reject). bad rút gọn
    về lane=red. Yellow ở tầng-1 = auto (khớp định nghĩa 'bad' dispatch — ghi rõ để không đọc nhầm
    là regression)."""
    owner = _owner_of("L006")
    _seed_assessment(owner, "yellow")
    try:
        d, reason = disburse_decision(_FakeConn(), {"loan_id": "L006", "amount": 300_000_000})
        assert d == "auto", "yellow KHÔNG chặn auto tầng-1 (chỉ red chặn)"
        assert "ngưỡng" in reason
    finally:
        _rm_assessments(owner)


@requires_test_db  # GHI assessments → chỉ test-db (siết architect)
def test_tier2_yellow_verdict_human():
    """Tầng 2 (700tr) verdict YELLOW (không green) → người."""
    owner = _owner_of("L007")
    _seed_assessment(owner, "yellow")
    try:
        d, _ = disburse_decision(_FakeConn(), {"loan_id": "L007", "amount": 700_000_000})
        assert d == "human"
    finally:
        _rm_assessments(owner)


@requires_test_db  # GHI assessments → chỉ test-db (siết architect)
def test_latest_verdict_picks_newest():
    """Nhiều assessment 1 owner → latest_verdict lấy MỚI NHẤT (created_at DESC, id DESC)."""
    owner = _owner_of("L007")
    _seed_assessment(owner, "red")
    newest = _seed_assessment(owner, "green")
    try:
        v = latest_verdict("L007")
        assert v is not None and v["id"] == newest and v["lane"] == "green"
    finally:
        _rm_assessments(owner)


@requires_db
def test_latest_verdict_no_loan_none():
    """loan không tồn tại → latest_verdict None (không crash)."""
    assert latest_verdict("NOEXIST_LOAN_ZZZ") is None


# ── 2b. D-90: `ops_disburse` args (amount_vnd/application_id) — bug MA TRẬN 3 TẦNG chết lặng lẽ ──
# E2E hai cửa lộ ra: disburse_decision chỉ đọc args["amount"]/args["loan_id"] (key của tool
# `disburse` cũ) — ops_disburse (LAB port T12-3) truyền amount_vnd/application_id (key KHÁC) →
# amount luôn None → parse lỗi → ('human', None) LẶNG LẼ cho MỌI ca, bất kể tầng. Fail-closed nên
# "an toàn" nhưng giết 100% tự động hoá làn LAB. Repro thật (E2E lead chạy): APP08 300tr/consumer/
# ready_to_disburse/human_approval=not_required qua ops_disburse vẫn ra approval_required — lẽ ra
# tầng-1 (<500tr) auto. Test dưới dùng APP01 (seed thật, C004/400tr/ready_to_disburse) làm analog.


@requires_db  # latest_verdict luôn chạm DB thật (application_id lookup), kể cả no-verdict path
def test_ops_disburse_shape_tier1_no_verdict_auto():
    """(a) amount_vnd=300tr + application_id KHÔNG TỒN TẠI (no-verdict, như test_tier1 loan) →
    tầng 1 → auto — TRƯỚC FIX: rơi thẳng human vì amount luôn None (bug D-90)."""
    d, reason = disburse_decision(_FakeConn(), {"application_id": "NOEXIST_APP_T89", "amount_vnd": 300_000_000})
    assert d == "auto"
    assert "ngưỡng" in reason


@requires_db
def test_ops_disburse_shape_tier3_above_max_human():
    """(b) amount_vnd=3 tỷ (tầng 3) → luôn human, key amount_vnd (KHÔNG phải amount).

    T21-0: reason không còn None — mang số tiền + trần auto."""
    d, reason = disburse_decision(_FakeConn(), {"application_id": "NOEXIST_APP_T89", "amount_vnd": 3_000_000_000})
    assert d == "human"
    assert reason is not None and "Tầng 3" in reason


def test_ops_disburse_shape_amount_missing_entirely_human():
    """(c) args KHÔNG có cả amount lẫn amount_vnd → human (chống regress fail-closed, log.warning
    bắn ra — trước đây câm hoàn toàn, đây chính là lý do bug sống 1 tháng không ai biết). KHÔNG
    chạm DB (amount parse fail → return sớm, trước khi gọi latest_verdict) → không cần @requires_db.

    T21-0: reason không còn None — MỌI nhánh human đều có reason, kể cả amount-không-parse-được."""
    d, reason = disburse_decision(_FakeConn(), {"application_id": "NOEXIST_APP_T89"})
    assert d == "human"
    assert reason is not None and len(reason) > 0


@requires_db
def test_old_disburse_shape_amount_loan_id_still_wins_over_vnd_keys():
    """(d) args CŨ (amount/loan_id, tool `disburse`) — amount ưu tiên amount_vnd khi CẢ HAI có mặt
    (không xảy ra thực tế — 2 tool tách key hẳn — nhưng khoá tính DETERMINISTIC không đảo thứ tự)."""
    d, reason = disburse_decision(
        _FakeConn(), {"loan_id": "NOEXIST_LOAN_T73", "amount": 300_000_000, "amount_vnd": 999_000_000_000}
    )
    assert d == "auto"  # amount (300tr, tầng 1) THẮNG amount_vnd (999 tỷ, sẽ ra human nếu bị đọc nhầm)
    assert "ngưỡng" in reason


@requires_test_db  # GHI assessments → chỉ test-db (siết architect)
def test_ops_disburse_shape_green_verdict_via_application_id_auto():
    """Verdict-aware ĐẦY ĐỦ cũng chạy qua application_id: owner APP01 (C004) có assessment GREEN,
    verdict PHỦ ĐỦ 700tr (D-98) → tầng-2 (700tr, amount_vnd) → auto + reason dẫn #id — y hệt
    test_tier2_green_verdict_auto_reason_id nhưng qua đường applications (không phải loans)."""
    owner = _owner_of_app("APP01")
    aid = _seed_assessment(owner, "green", loan_amount_vnd=700_000_000)
    try:
        d, reason = disburse_decision(_FakeConn(), {"application_id": "APP01", "amount_vnd": 700_000_000})
        assert d == "auto"
        assert f"#{aid}" in reason and "XANH" in reason
    finally:
        _rm_assessments(owner)


@requires_test_db  # GHI assessments → chỉ test-db (siết architect)
def test_ops_disburse_shape_red_verdict_via_application_id_blocks_tier1():
    """Verdict RED qua application_id chặn auto tầng-1 — y hệt loan_id path (test_tier1_red_verdict_blocks_auto)."""
    owner = _owner_of_app("APP05")  # APP05: C022, 300tr, ready_to_disburse
    _seed_assessment(owner, "red")
    try:
        d, _ = disburse_decision(_FakeConn(), {"application_id": "APP05", "amount_vnd": 300_000_000})
        assert d == "human"
    finally:
        _rm_assessments(owner)


@requires_db
def test_ops_disburse_real_app01_repro_matches_dispatch_case():
    """Tái hiện đúng ca thật dispatch báo (APP08 analog — APP01: 400tr/consumer/ready_to_disburse,
    KHÔNG có assessment seed) → tầng-1 PHẢI auto. Đây chính là ca TRƯỚC FIX ra approval_required sai."""
    d, reason = disburse_decision(_FakeConn(), {"application_id": "APP01", "amount_vnd": 400_000_000})
    assert d == "auto", "APP01 400tr không verdict PHẢI auto tầng-1 — trước fix rơi human vì amount=None"
    assert "ngưỡng" in reason


# ── 2c. D-98: bịt fail-open tầng-2 — verdict PHẢI phủ số tiền/loại vay đang giải ngân ─────────
# Nợ architect ghi nhận sau review D-90/D-91: latest_verdict match theo owner MỚI NHẤT, bỏ qua
# loan_amount_vnd/loan_type — 1 assessment XANH cho 300tr có thể mở AUTO cho 1.8 tỷ (cùng owner).
# team-lead decide-and-log (đảo được, sếp override được): tầng-2 auto CÒN đòi verdict PHỦ ĐỦ ca.


@requires_test_db  # GHI assessments → chỉ test-db (siết architect)
def test_d98_green_verdict_covers_300tr_but_disburse_1_8ty_human():
    """Ca CHÍNH XÁC architect nêu làm nợ: assessment XANH cho 300tr KHÔNG được mở AUTO cho 1.8 tỷ
    (cùng owner, khác ca — verdict phải PHỦ ĐỦ số tiền đang giải ngân)."""
    owner = _owner_of("L006")
    _seed_assessment(owner, "green", loan_amount_vnd=300_000_000)
    try:
        d, _ = disburse_decision(_FakeConn(), {"loan_id": "L006", "amount": 1_800_000_000})
        assert d == "human", "verdict 300tr KHÔNG được phủ ca 1.8 tỷ — fail-open đã sửa"
    finally:
        _rm_assessments(owner)


@requires_test_db
def test_d98_green_verdict_covers_2ty_disburse_1_8ty_auto():
    """Verdict PHỦ ĐỦ (2 tỷ ≥ 1.8 tỷ đang giải ngân) → auto bình thường."""
    owner = _owner_of("L006")
    aid = _seed_assessment(owner, "green", loan_amount_vnd=2_000_000_000)
    try:
        d, reason = disburse_decision(_FakeConn(), {"loan_id": "L006", "amount": 1_800_000_000})
        assert d == "auto"
        assert f"#{aid}" in reason
    finally:
        _rm_assessments(owner)


@requires_test_db
def test_d98_green_verdict_null_amount_human_fail_closed():
    """loan_amount_vnd NULL trên assessment (LAB có thể ghi thiếu) → fail-closed — KHÔNG cho qua
    chỉ vì lane=green, đúng default an toàn hiện hành."""
    owner = _owner_of("L006")
    _seed_assessment(owner, "green", loan_amount_vnd=None)
    try:
        d, _ = disburse_decision(_FakeConn(), {"loan_id": "L006", "amount": 700_000_000})
        assert d == "human"
    finally:
        _rm_assessments(owner)


@requires_test_db
def test_d98_application_id_loan_type_mismatch_human():
    """Đường application_id: verdict.loan_type='secured' ≠ applications.loan_type='consumer'
    (APP01) → CẢ HAI phía đều xác định type mà LỆCH → human (dù verdict phủ đủ số tiền)."""
    owner = _owner_of_app("APP01")  # C004, loan_type='consumer'
    _seed_assessment(owner, "green", loan_amount_vnd=1_000_000_000, loan_type="secured")
    try:
        d, _ = disburse_decision(_FakeConn(), {"application_id": "APP01", "amount_vnd": 700_000_000})
        assert d == "human", "type lệch (cả 2 phía biết) PHẢI chặn — không phải chỉ số tiền"
    finally:
        _rm_assessments(owner)


@requires_test_db
def test_d98_loan_path_ignores_type_when_disburse_side_unknown():
    """Đường loan_id: verdict.loan_type CÓ set (vd 'secured') nhưng disburse_loan_type LUÔN None
    (`loans` không có cột type) → BỎ QUA so-type (KHÔNG chặn oan, 'chống siết quá tay') — verdict
    phủ đủ tiền → vẫn auto."""
    owner = _owner_of("L006")
    aid = _seed_assessment(owner, "green", loan_amount_vnd=1_000_000_000, loan_type="secured")
    try:
        d, reason = disburse_decision(_FakeConn(), {"loan_id": "L006", "amount": 700_000_000})
        assert d == "auto", "phía loans không biết type → KHÔNG được chặn oan"
        assert f"#{aid}" in reason
    finally:
        _rm_assessments(owner)


@requires_test_db
def test_d98_tier1_auto_unaffected_by_amount_coverage_check():
    """(f) Tầng-1 (300tr < ngưỡng 500tr) auto KHÔNG cần verdict PHỦ đủ tiền — luật D-98 CHỈ áp
    tầng-2. Verdict green nhưng loan_amount_vnd RẤT NHỎ (100tr, < 300tr đang giải ngân) → tầng-1
    VẪN auto (verdict không xấu là đủ điều kiện tầng-1, không cần phủ tiền)."""
    owner = _owner_of("L006")
    _seed_assessment(owner, "green", loan_amount_vnd=100_000_000)  # < 300tr disburse, cố ý
    try:
        d, reason = disburse_decision(_FakeConn(), {"loan_id": "L006", "amount": 300_000_000})
        assert d == "auto"
        assert "ngưỡng" in reason
    finally:
        _rm_assessments(owner)


@requires_test_db
def test_d98_tier3_always_human_unaffected():
    """(f) Tầng-3 (>2e9) LUÔN người bất kể verdict phủ tiền cỡ nào — D-98 KHÔNG đổi tầng-3."""
    owner = _owner_of("L006")
    _seed_assessment(owner, "green", loan_amount_vnd=10_000_000_000)  # thừa phủ, vẫn phải human
    try:
        d, _ = disburse_decision(_FakeConn(), {"loan_id": "L006", "amount": 2_000_000_001})
        assert d == "human"
    finally:
        _rm_assessments(owner)


# ── 3. DB-error path (conn riêng — verdict lỗi KHÔNG poison gated tx) ─────────


def test_latest_verdict_db_error_returns_none(monkeypatch):
    """DB lỗi khi đọc verdict → None (coi như không verdict), KHÔNG raise ra ngoài."""
    import app.orch.verdict as v

    monkeypatch.setattr(v, "DATABASE_URL", "postgresql://bad:bad@localhost:1/nope")
    assert v.latest_verdict("L007") is None  # nuốt lỗi → None, không nổ


def test_disburse_decision_db_error_tier1_still_auto(monkeypatch):
    """DB lỗi verdict + tầng 1 → vẫn auto (fail về hành vi hiện hành — infra chớp không đổi hành vi)."""
    import app.orch.verdict as v

    monkeypatch.setattr(v, "DATABASE_URL", "postgresql://bad:bad@localhost:1/nope")
    d, _ = v.disburse_decision(_FakeConn(), {"loan_id": "L006", "amount": 300_000_000})
    assert d == "auto"  # verdict None (DB lỗi) → tầng 1 không bad → auto


# ── 3.5 T21-0 — reason NGẮN CÓ SỐ cho MỌI nhánh human (D-96 "nút cổ chai mù") ────────────────────


def test_t21_0_auto_reasons_unchanged_by_this_change():
    """T21-0 CHỈ đổi reason nhánh HUMAN — auto (tầng 1 không verdict) giữ NGUYÊN câu cũ y hệt."""
    d, reason = disburse_decision(_FakeConn(), {"loan_id": "NOEXIST_LOAN_T73", "amount": 300_000_000})
    assert d == "auto"
    assert reason == "Tự động duyệt theo rule: số tiền dưới ngưỡng 500,000,000 VND"


@requires_test_db  # GHI assessments → chỉ test-db (siết architect)
def test_t21_0_tier1_red_reason_has_id_lane_and_age():
    """Nhánh tầng-1 bị verdict RED chặn → reason mang #id + lane=red + tuổi hiển thị."""
    owner = _owner_of("L006")
    aid = _seed_assessment(owner, "red")
    try:
        d, reason = disburse_decision(_FakeConn(), {"loan_id": "L006", "amount": 300_000_000})
        assert d == "human"
        assert f"#{aid}" in reason
        assert "lane=red" in reason
        assert "ngày trước" in reason  # tuổi CHỈ hiển thị, không chặn (T21-0 decide-and-log nhẹ)
    finally:
        _rm_assessments(owner)


@requires_test_db  # GHI assessments → chỉ test-db (siết architect)
def test_t21_0_tier2_yellow_reason_has_id_and_lane():
    """Nhánh tầng-2 verdict lane≠green (yellow) → reason mang #id + lane thật (không hardcode 'red')."""
    owner = _owner_of("L007")
    aid = _seed_assessment(owner, "yellow")
    try:
        d, reason = disburse_decision(_FakeConn(), {"loan_id": "L007", "amount": 700_000_000})
        assert d == "human"
        assert f"#{aid}" in reason
        assert "lane=yellow" in reason
    finally:
        _rm_assessments(owner)


@requires_test_db  # GHI assessments → chỉ test-db (siết architect)
def test_t21_0_tier2_green_not_covering_reason_says_khong_phu_du():
    """Nhánh tầng-2 verdict GREEN nhưng KHÔNG phủ đủ ca (300tr cho ca 700tr, D-98) → reason
    "Verdict không phủ đủ" kèm CẢ 2 số tiền (verdict vs ca đang giải ngân)."""
    owner = _owner_of("L007")
    aid = _seed_assessment(owner, "green", loan_amount_vnd=300_000_000)
    try:
        d, reason = disburse_decision(_FakeConn(), {"loan_id": "L007", "amount": 700_000_000})
        assert d == "human"
        assert "Verdict không phủ đủ" in reason
        assert f"#{aid}" in reason
        assert "300,000,000" in reason
        assert "700,000,000" in reason
    finally:
        _rm_assessments(owner)


def test_t21_0_tier2_no_verdict_reason_is_chua_co_tham_dinh():
    """Nhánh tầng-2 KHÔNG có assessment nào → reason đúng NGUYÊN VĂN 'Chưa có thẩm định'."""
    d, reason = disburse_decision(_FakeConn(), {"loan_id": "NOEXIST_LOAN_T73", "amount": 700_000_000})
    assert d == "human"
    assert reason == "Chưa có thẩm định"


def test_t21_0_tier3_reason_has_amount_and_cap():
    """Nhánh tầng-3 → reason 'Tầng 3' kèm số tiền đang giải ngân + trần auto (không cần verdict)."""
    d, reason = disburse_decision(_FakeConn(), {"loan_id": "NOEXIST_LOAN_T73", "amount": 2_200_000_000})
    assert d == "human"
    assert "Tầng 3" in reason
    assert "2,200,000,000" in reason
    assert "2,000,000,000" in reason


# ── 4. Rider — reset_demo wipe conversation dirs ─────────────────────────────


@requires_test_db  # PHÁ HOẠI: reset_demo wipe runtime + folder → CHỈ test-db riêng (T7-4 rider sự cố)
def test_reset_demo_wipes_conversation_dirs():
    """reset_demo xoá dir con trong CONV_ROOT, GIỮ CONV_ROOT (folder neo mồ côi khỏi tích tụ)."""
    from app.orch.main_session import CONV_ROOT

    CONV_ROOT.mkdir(parents=True, exist_ok=True)
    d = CONV_ROOT / "t73-rider-fake"
    d.mkdir(exist_ok=True)
    (d / "neo.txt").write_text("x")
    from app.db.reset_demo import reset_demo

    r = reset_demo(DATABASE_URL)
    assert r["_conversation_dirs_wiped"] >= 1
    assert CONV_ROOT.exists()  # root GIỮ
    assert not d.exists()  # dir con xoá
