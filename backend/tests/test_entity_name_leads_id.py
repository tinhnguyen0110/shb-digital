"""[BACKEND] eval 23/8 (1) — SPEC §15 "TÊN cho model, ID cho code" áp cho THỰC THỂ.

Bằng chứng: đo 445 lượt rò rỉ mã nội bộ / 20 ca eval (C9xx 74 · P0xx 16 · COL9xx 8 · L0xx 9 lượt).
`cust_get` trả `ownerId: "C902"` làm field NỔI BẬT NHẤT trong output → agent chép y nguyên vào
câu trả lời cho người dùng. Sửa: output tool DẪN BẰNG TÊN (người/tài sản/gói vay), id LÙI XUỐNG
nhưng KHÔNG BỊ BỎ (vẫn cần cho code/trace). Áp cho cust_get/cust_search/credit_assess/legal_*/
ops_app_get/product_suggest/legal_related_exposure (LAB sửa trước, re-sync byte-identical vỏ).

Test canh 2 bất biến cho MỖI tool: (1) có field tên người-đọc-được, khác rỗng; (2) id/mã gốc
vẫn còn nguyên giá trị đúng — ĐỔI THỨ NỔI BẬT, KHÔNG BỎ ID."""

from __future__ import annotations

import psycopg2
from roles._retrieval.functions import legal_related_exposure
from roles.credit.functions import credit_assess, cust_get, cust_search
from roles.legal.functions import (
    legal_check_compliance,
    legal_check_docs,
    legal_check_police,
    legal_verify_employment,
)
from roles.operations.functions import ops_app_get
from roles.products.functions import product_suggest

from app.db.config import DATABASE_URL
from app.mount.pg_adapter import PGConnAdapter, acquire, release

from .conftest import requires_db


def _has_police_and_employment(owner_id: str) -> bool:
    conn = psycopg2.connect(DATABASE_URL)
    try:
        cur = conn.cursor()
        cur.execute("SELECT count(*) FROM police_records WHERE owner_id=%s", (owner_id,))
        has_police = cur.fetchone()[0] > 0
        cur.execute("SELECT count(*) FROM employment_records WHERE owner_id=%s", (owner_id,))
        has_emp = cur.fetchone()[0] > 0
        return has_police and has_emp
    finally:
        conn.close()


@requires_db
def test_cust_search_name_leads_id_present():
    pg = acquire()
    ad = PGConnAdapter(pg)
    try:
        out = cust_search(ad, "Nguyễn Văn An")
        pg.commit()
        assert out["items"], "cần ít nhất 1 kết quả để test có ý nghĩa"
        item = out["items"][0]
        assert item["name"], "tên phải khác rỗng"
        assert item["id"] == "C001"  # id vẫn còn nguyên, đúng giá trị
    finally:
        ad.close_cursors()
        release(pg)


@requires_db
def test_cust_get_name_leads_id_present_customer():
    pg = acquire()
    ad = PGConnAdapter(pg)
    try:
        out = cust_get(ad, "C001")["item"]
        pg.commit()
        assert out["name"] == "Nguyễn Văn An"
        assert out["profile"]["id"] == "C001"  # id trong profile vẫn còn nguyên
        assert out["profile"]["full_name"] == "Nguyễn Văn An"
    finally:
        ad.close_cursors()
        release(pg)


@requires_db
def test_cust_get_name_leads_id_present_business():
    pg = acquire()
    ad = PGConnAdapter(pg)
    try:
        out = cust_get(ad, "B001")["item"]
        pg.commit()
        assert out["name"]
        assert out["profile"]["id"] == "B001"
    finally:
        ad.close_cursors()
        release(pg)


@requires_db
def test_cust_get_collateral_type_label_id_present():
    """COL01 thuộc C002 (seed baseline) — collateral phải có typeLabel tiếng Việt, id nguyên vẹn."""
    pg = acquire()
    ad = PGConnAdapter(pg)
    try:
        out = cust_get(ad, "C002")["item"]
        pg.commit()
        cols = out["collaterals"]
        assert cols, "C002 seed baseline phải có ít nhất 1 collateral (COL01)"
        col = next(c for c in cols if c["id"] == "COL01")
        assert col["typeLabel"] in ("Nhà", "Đất", "Ô tô")  # dịch tiếng Việt, không phải id/type trần
        assert col["type"]  # type gốc vẫn còn (cho code dùng)
    finally:
        ad.close_cursors()
        release(pg)


@requires_db
def test_credit_assess_name_leads_ownerid_present():
    pg = acquire()
    ad = PGConnAdapter(pg)
    try:
        out = credit_assess(ad, "C001", 100_000_000)["item"]
        pg.commit()
        assert out["name"] == "Nguyễn Văn An"
        assert out["ownerId"] == "C001"  # id vẫn còn nguyên
        keys = list(out.keys())
        assert keys.index("name") < keys.index("ownerId"), "name PHẢI đứng trước ownerId trong dict"
    finally:
        ad.close_cursors()
        release(pg)


@requires_db
def test_legal_check_docs_ownername_leads_id_present():
    pg = acquire()
    ad = PGConnAdapter(pg)
    try:
        out = legal_check_docs(ad, "C002", loan_type="secured", collateral_id="COL01")["item"]
        pg.commit()
        assert out["ownerName"]
        assert out["ownerId"] == "C002"
        assert out["collateral"]["typeLabel"] in ("Nhà", "Đất", "Ô tô")
        assert out["collateral"]["id"] == "COL01"
    finally:
        ad.close_cursors()
        release(pg)


@requires_db
def test_legal_check_compliance_ownername_leads_id_present():
    pg = acquire()
    ad = PGConnAdapter(pg)
    try:
        out = legal_check_compliance(ad, "C001", "gambling")["item"]
        pg.commit()
        assert out["ownerName"] == "Nguyễn Văn An"
        assert out["ownerId"] == "C001"
    finally:
        ad.close_cursors()
        release(pg)


@requires_db
def test_legal_check_police_ownername_leads_id_present():
    owner = next((c for c in ("C001", "C002", "C003") if _has_police_and_employment(c)), None)
    assert owner, "cần ít nhất 1 owner seed baseline có police_records để test có ý nghĩa"
    pg = acquire()
    ad = PGConnAdapter(pg)
    try:
        out = legal_check_police(ad, owner)
        pg.commit()
        assert out["found"] is True
        assert out["item"]["ownerName"]
        assert out["item"]["ownerId"] == owner
    finally:
        ad.close_cursors()
        release(pg)


@requires_db
def test_legal_verify_employment_ownername_leads_id_present():
    owner = next((c for c in ("C001", "C002", "C003") if _has_police_and_employment(c)), None)
    assert owner
    pg = acquire()
    ad = PGConnAdapter(pg)
    try:
        out = legal_verify_employment(ad, owner)
        pg.commit()
        assert out["found"] is True
        assert out["item"]["ownerName"]
        assert out["item"]["ownerId"] == owner
    finally:
        ad.close_cursors()
        release(pg)


@requires_db
def test_ops_app_get_ownername_productname_lead_ids_present():
    pg = acquire()
    ad = PGConnAdapter(pg)
    try:
        out = ops_app_get(ad, "APP01")["item"]
        pg.commit()
        assert out["ownerName"]
        assert out["applicationId"] == "APP01"
        assert out["ownerId"] == "C004"
        assert out["productName"]  # APP01 -> P004, tên gói phải có
        assert out["productId"] == "P004"
        keys = list(out.keys())
        assert keys.index("ownerName") < keys.index("applicationId"), "ownerName PHẢI dẫn đầu"
    finally:
        ad.close_cursors()
        release(pg)


@requires_db
def test_product_suggest_name_leads_id_present():
    pg = acquire()
    ad = PGConnAdapter(pg)
    try:
        out = product_suggest(ad, "C001", 100_000_000)["item"]
        pg.commit()
        assert out["ownerName"] == "Nguyễn Văn An"
        assert out["ownerId"] == "C001"
        pool = out["eligibleOptions"] or out["ineligible"]
        assert pool, "cần ít nhất 1 gói (eligible hoặc ineligible) để test có ý nghĩa"
        assert pool[0]["name"]
        assert pool[0]["id"].startswith("P")  # id gói vẫn còn nguyên
    finally:
        ad.close_cursors()
        release(pg)


@requires_db
def test_legal_related_exposure_names_lead_ids_present():
    """C013 (seed baseline: chủ B002+B004, xem seed_retrieval.py seed_relations) có nhóm liên quan."""
    pg = acquire()
    ad = PGConnAdapter(pg)
    try:
        out = legal_related_exposure(ad, "C013")
        pg.commit()
        assert out["found"] is True
        assert out["ownerName"]
        assert out["owner"] == "C013"
        assert out["group_members"], "C013 seed baseline phải có nhóm liên quan (B002/B004)"
        for m in out["group_members"]:
            assert m["name"], f"thành viên nhóm {m['id']} thiếu tên"
            assert m["id"]  # id vẫn còn nguyên
    finally:
        ad.close_cursors()
        release(pg)
