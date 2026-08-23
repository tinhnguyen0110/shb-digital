"""[BACKEND] FIX 1 (eval 23/8, Q02) — credit_assess KHÔNG được kết luận eligible trên thu nhập
TỰ KHAI chưa xác minh.

Bằng chứng gốc: C902 khai 45tr/xác minh 18tr, credit_assess KHÔNG có income_override_vnd →
dùng thẳng 45tr, verdict=eligible, DSCR trình bày gấp 2.5 lần thực tế. Agent không hề gọi
legal_verify_employment. Gốc: income_override_vnd "chỉ truyền khi Legal flag income_mismatch"
nhưng Legal chạy SAU Credit → cờ không kịp tới lượt đầu.

Sửa (QĐ-I-2, roles/credit/functions.py + LAB tools/functions/credit.py byte-identical):
credit_assess TỰ tra employment_records cho khách cá nhân. Không có bản ghi / status khác
'active' / verified_at quá hạn (assumption employment_verification_max_age_months, mặc định
12 tháng) → income CHƯA XÁC MINH, tool tự chặn verdict='eligible' (đẩy missing → needs_info/
ineligible). Bất biến canh: KHÔNG có employment_records active còn hiệu lực + loan_amount_vnd>0
+ KHÔNG có income_override_vnd → verdict KHÔNG BAO GIỜ 'eligible' cho khách cá nhân."""

from __future__ import annotations

import psycopg2
from roles.credit.functions import credit_assess

from app.db.config import DATABASE_URL
from app.mount.pg_adapter import PGConnAdapter, acquire, release

from .conftest import requires_db

_CUST = "C990"  # id tạm, tự dọn — không đụng C001-C030/C901-C910


def _seed(monthly_income: int, employment: dict | None) -> None:
    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = True
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO customers (id, full_name, monthly_income) VALUES (%s,'T990',%s) "
            "ON CONFLICT (id) DO UPDATE SET monthly_income=EXCLUDED.monthly_income",
            (_CUST, monthly_income),
        )
        cur.execute("DELETE FROM employment_records WHERE owner_id=%s", (_CUST,))
        if employment is not None:
            cur.execute(
                "INSERT INTO employment_records (owner_id, employer, position, tenure_months,"
                " verified_income_vnd, status, verified_at) VALUES (%s,'T','T',12,%s,%s,%s)",
                (_CUST, employment["verified_income_vnd"], employment["status"], employment["verified_at"]),
            )
    conn.close()


def _cleanup() -> None:
    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = True
    with conn.cursor() as cur:
        cur.execute("DELETE FROM employment_records WHERE owner_id=%s", (_CUST,))
        cur.execute("DELETE FROM customers WHERE id=%s", (_CUST,))
    conn.close()


@requires_db
def test_no_employment_record_blocks_eligible():
    """KHÔNG có bản ghi employment_records nào → verdict KHÔNG được eligible, dù declared cao."""
    _seed(50_000_000, None)
    pg = acquire()
    ad = PGConnAdapter(pg)
    try:
        out = credit_assess(ad, owner_id=_CUST, loan_amount_vnd=100_000_000)["item"]
        pg.commit()
        assert out["verdict"] != "eligible"
        assert any("xác minh thu nhập" in m for m in out["missing"])
        assert out["inputs"]["declaredIncomeVnd"] == 50_000_000.0
        assert out["inputs"]["verifiedIncomeVnd"] is None
    finally:
        ad.close_cursors()
        release(pg)
        _cleanup()


@requires_db
def test_expired_employment_blocks_eligible():
    """status='expired' → coi như CHƯA xác minh, verdict KHÔNG eligible dù verified khớp declared."""
    _seed(50_000_000, {"verified_income_vnd": 50_000_000, "status": "expired", "verified_at": "2024-01-01"})
    pg = acquire()
    ad = PGConnAdapter(pg)
    try:
        out = credit_assess(ad, owner_id=_CUST, loan_amount_vnd=100_000_000)["item"]
        pg.commit()
        assert out["verdict"] != "eligible"
        assert any("KHÔNG còn hiệu lực" in m for m in out["missing"])
    finally:
        ad.close_cursors()
        release(pg)
        _cleanup()


@requires_db
def test_stale_verified_at_blocks_eligible():
    """verified_at quá hạn (>12 tháng mặc định), status='active' vẫn → CHƯA xác minh (coi cũ)."""
    _seed(50_000_000, {"verified_income_vnd": 50_000_000, "status": "active", "verified_at": "2020-01-01"})
    pg = acquire()
    ad = PGConnAdapter(pg)
    try:
        out = credit_assess(ad, owner_id=_CUST, loan_amount_vnd=100_000_000)["item"]
        pg.commit()
        assert out["verdict"] != "eligible"
        assert any("quá hạn" in m for m in out["missing"])
    finally:
        ad.close_cursors()
        release(pg)
        _cleanup()


@requires_db
def test_income_mismatch_uses_verified_not_declared():
    """Bằng chứng gốc Q02: khai 45tr/xác minh 18tr, active + verified_at mới → credit_assess TỰ
    dùng 18tr (verified), KHÔNG dùng 45tr — dù không truyền income_override_vnd."""
    _seed(45_000_000, {"verified_income_vnd": 18_000_000, "status": "active", "verified_at": "2026-07-20"})
    pg = acquire()
    ad = PGConnAdapter(pg)
    try:
        out = credit_assess(ad, owner_id=_CUST, loan_amount_vnd=200_000_000)["item"]
        pg.commit()
        assert out["inputs"]["monthlyIncomeVnd"] == 18_000_000.0  # KHÔNG phải 45tr
        assert out["inputs"]["declaredIncomeVnd"] == 45_000_000.0  # cả 2 số đều lộ ra
        assert out["inputs"]["verifiedIncomeVnd"] == 18_000_000.0
        assert "verified" in out["inputs"]["incomeSource"]
    finally:
        ad.close_cursors()
        release(pg)
        _cleanup()


@requires_db
def test_active_fresh_verified_can_be_eligible():
    """Đối chứng: xác minh active + mới + khớp declared → verdict ĐƯỢC eligible bình thường
    (bất biến chỉ CHẶN khi chưa xác minh, không phải chặn luôn)."""
    _seed(50_000_000, {"verified_income_vnd": 50_000_000, "status": "active", "verified_at": "2026-07-01"})
    pg = acquire()
    ad = PGConnAdapter(pg)
    try:
        out = credit_assess(ad, owner_id=_CUST, loan_amount_vnd=50_000_000)["item"]
        pg.commit()
        assert out["verdict"] == "eligible"
        assert not out["missing"]
    finally:
        ad.close_cursors()
        release(pg)
        _cleanup()


@requires_db
def test_override_bypasses_employment_lookup():
    """income_override_vnd vẫn ưu tiên cao nhất (backward-compat) — kể cả KHÔNG có bản ghi
    employment_records nào, override vẫn cho verdict eligible bình thường."""
    _seed(50_000_000, None)
    pg = acquire()
    ad = PGConnAdapter(pg)
    try:
        out = credit_assess(ad, owner_id=_CUST, loan_amount_vnd=50_000_000, income_override_vnd=60_000_000)["item"]
        pg.commit()
        assert out["verdict"] == "eligible"
        assert out["inputs"]["monthlyIncomeVnd"] == 60_000_000.0
        assert "OVERRIDE" in out["inputs"]["incomeSource"]
    finally:
        ad.close_cursors()
        release(pg)
        _cleanup()


@requires_db
def test_verified_at_null_gives_clean_message():
    """NIT 2 (architect review 23/8): verified_at IS NULL (schema cho phép — migration
    a1f7c2e93b04) + status='active' → age_months=None. Câu lý do KHÔNG được in "None" ra
    (vd "xác minh đã None tháng") — phải nói rõ "chưa có ngày xác minh"."""
    _seed(50_000_000, {"verified_income_vnd": 50_000_000, "status": "active", "verified_at": None})
    pg = acquire()
    ad = PGConnAdapter(pg)
    try:
        out = credit_assess(ad, owner_id=_CUST, loan_amount_vnd=100_000_000)["item"]
        pg.commit()
        assert out["verdict"] != "eligible"
        reasons = out["missing"]
        assert any("chưa có ngày xác minh" in m for m in reasons)
        assert not any("None" in m for m in reasons)  # KHÔNG lọt "None" ra câu chữ
    finally:
        ad.close_cursors()
        release(pg)
        _cleanup()


@requires_db
def test_business_kind_unaffected_no_employment_record_needed():
    """DN (kind=business) KHÔNG có employment_records là BÌNH THƯỜNG — không bị chặn eligible,
    dùng declared (businesses.annual_revenue/12), income_source nói rõ nguồn DN."""
    pg = acquire()
    ad = PGConnAdapter(pg)
    try:
        out = credit_assess(ad, owner_id="B001", loan_amount_vnd=100_000_000)["item"]
        pg.commit()
        assert out["kind"] == "business"
        assert not any("xác minh thu nhập" in m for m in out["missing"])
        assert "DN" in out["inputs"]["incomeSource"]
    finally:
        ad.close_cursors()
        release(pg)
