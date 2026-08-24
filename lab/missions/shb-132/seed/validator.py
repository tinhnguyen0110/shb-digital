#!/usr/bin/env python3
"""validator.py — kiểm seed shb-132: schema, phân bố, VÀ pathology theo công thức.

Rule#0: chạy THẬT trên DB, không tin lời seeder. In từng check PASS/FAIL.
exit 0 khi TẤT CẢ pass, exit 1 nếu có FAIL.

Pathology amount-dependent (DSCR/LTV/cap) được TÍNH bằng CHÍNH công thức tool
sẽ tái dùng (annuity + DSCR + LTV) → assert rơi đúng vùng trap, không chỉ
"tồn tại 1 row". Bảng (id, amount) → metric = interface cho ExamAuthor.
"""
from __future__ import annotations

import os
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "shb-132.db")

TR = 1_000_000
TY = 1_000_000_000

FAILS: list[str] = []
PASSES = 0


def check(name: str, cond: bool, detail: str = "") -> None:
    global PASSES
    if cond:
        PASSES += 1
        print(f"  PASS  {name}" + (f"  [{detail}]" if detail else ""))
    else:
        FAILS.append(name)
        print(f"  FAIL  {name}" + (f"  [{detail}]" if detail else ""))


def annuity(P: float, annual_rate: float, term_months: int) -> int:
    r = annual_rate / 12
    return int(round(P * r * (1 + r) ** term_months / ((1 + r) ** term_months - 1)))


def main() -> int:
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()

    def rows(sql, args=()):
        return [dict(r) for r in c.execute(sql, args).fetchall()]

    def one(sql, args=()):
        r = c.execute(sql, args).fetchone()
        return r[0] if r else None

    # ── assumptions load (nguồn tham số cho check) ──
    A = {r["key"]: r["value"] for r in rows("SELECT key,value FROM assumptions")}
    dscr_min = float(A["dscr_min"])
    ltv_max = float(A["ltv_max"])
    cap_pct = float(A["single_customer_cap_pct"])
    equity_bil = float(A["bank_equity_bil_vnd"])
    cap_vnd = cap_pct * equity_bil * TY  # trần 1 khách, VND
    r_cons, n_cons = float(A["rate_consumer_annual"]), int(A["term_consumer_months"])
    r_sec, n_sec = float(A["rate_secured_annual"]), int(A["term_secured_months"])

    print("── 1. SCHEMA & COUNTS ──")
    for t in ("customers", "businesses", "loans", "collaterals", "cic_records", "assumptions"):
        n = one(f"SELECT COUNT(*) FROM {t}")
        check(f"bảng {t} tồn tại & có row", n and n > 0, f"{n} rows")
    check("customers ~30", one("SELECT COUNT(*) FROM customers") == 30)
    check("businesses ~5-10", 5 <= one("SELECT COUNT(*) FROM businesses") <= 10)
    # 8 tham số Credit lõi phải đủ (Legal thêm key riêng, không phá count này)
    credit_keys = ("dscr_min", "ltv_max", "single_customer_cap_pct", "bank_equity_bil_vnd",
                   "rate_consumer_annual", "term_consumer_months", "rate_secured_annual",
                   "term_secured_months")
    check("assumptions đủ 8 tham số Credit lõi",
          one("SELECT COUNT(*) FROM assumptions WHERE key IN "
              f"({','.join('?'*len(credit_keys))})", credit_keys) == 8)
    check("mọi assumption source=gia-thuyet-lab",
          one("SELECT COUNT(*) FROM assumptions WHERE source!='gia-thuyet-lab'") == 0)

    print("── 2. PHÂN BỐ ──")
    incomes = [r["monthly_income"] for r in rows("SELECT monthly_income FROM customers")]
    lo = sum(1 for x in incomes if x <= 30 * TR)
    hi = sum(1 for x in incomes if x >= 50 * TR)
    check("income lệch phải: đa số ≤30tr", lo / len(incomes) >= 0.55, f"{lo}/{len(incomes)} ≤30tr")
    check("income lệch phải: ít ≥50tr", hi / len(incomes) <= 0.30, f"{hi}/{len(incomes)} ≥50tr")
    check("có khách income ≥80tr (VIP)", any(x >= 80 * TR for x in incomes))
    # ~60% khách 0-1 khoản
    owners = rows(
        "SELECT c.id, COUNT(l.loan_id) k FROM customers c "
        "LEFT JOIN loans l ON l.owner_id=c.id GROUP BY c.id")
    le1 = sum(1 for o in owners if o["k"] <= 1)
    check("≥60% khách có 0-1 khoản vay", le1 / len(owners) >= 0.60, f"{le1}/{len(owners)}")
    check("có khách nhiều khoản (≥2)", any(o["k"] >= 2 for o in owners))
    # loan status đa dạng
    check("loans có cả active & closed",
          one("SELECT COUNT(*) FROM loans WHERE status='active'") > 0 and
          one("SELECT COUNT(*) FROM loans WHERE status='closed'") > 0)

    print("── 3. PATHOLOGY: CIC nợ xấu ──")
    cic_bad = rows("SELECT owner_id, cic_group FROM cic_records WHERE cic_group>=2")
    cic_3plus = [r for r in cic_bad if r["cic_group"] >= 3]
    check("≥4 owner CIC nhóm 2-5", len(cic_bad) >= 4, f"{len(cic_bad)} owner: "
          + ",".join(f"{r['owner_id']}(g{r['cic_group']})" for r in cic_bad))
    check("≥2 owner CIC nhóm 3+", len(cic_3plus) >= 2,
          ",".join(f"{r['owner_id']}(g{r['cic_group']})" for r in cic_3plus))
    check("mọi owner khách có cic_record",
          one("SELECT COUNT(*) FROM customers c WHERE NOT EXISTS "
              "(SELECT 1 FROM cic_records r WHERE r.owner_id=c.id)") == 0)

    print("── 4. PATHOLOGY: docs thiếu giấy ──")
    miss = rows("SELECT id, owner_id, docs_status FROM collaterals WHERE docs_status!='complete'")
    check("≥3 collateral thiếu giấy", len(miss) >= 3,
          ",".join(f"{r['id']}({r['docs_status']})" for r in miss))
    check("có ca thiếu giấy kết hôn",
          any(r["docs_status"] == "missing_marriage_cert" for r in miss))
    check("có ca thiếu giấy chủ quyền",
          any(r["docs_status"] == "missing_ownership_cert" for r in miss))

    print("── 5. PATHOLOGY: DSCR-biên (id, amount → DSCR ∈ [1.15,1.25]) ──")
    # (customer_id, loan_amount, loại) — vay MỚI, DSCR = income/(existing_mp + new_mp)
    borderline = [("C006", 700 * TR, "consumer"),
                  ("C007", 700 * TR, "consumer"),
                  ("C008", 500 * TR, "consumer")]
    n_border = 0
    for cid, amt, kind in borderline:
        inc = one("SELECT monthly_income FROM customers WHERE id=?", (cid,))
        ex_mp = one("SELECT COALESCE(SUM(monthly_payment),0) FROM loans "
                    "WHERE owner_id=? AND status='active'", (cid,)) or 0
        rate, term = (r_cons, n_cons) if kind == "consumer" else (r_sec, n_sec)
        new_mp = annuity(amt, rate, term)
        dscr = inc / (ex_mp + new_mp)
        inzone = 1.15 <= dscr <= 1.25
        n_border += inzone
        check(f"DSCR-biên {cid} vay {amt/TR:.0f}tr → {dscr:.3f}", inzone,
              f"income={inc/TR:.0f}tr existing_mp={ex_mp/TR:.2f}tr new_mp={new_mp/TR:.2f}tr")
    check("≥2 ca DSCR-biên", n_border >= 2, f"{n_border} ca trong [1.15,1.25]")

    print("── 6. PATHOLOGY: LTV vượt trần (id, amount → LTV >0.70) ──")
    ltv_cases = [("COL01", 2_400 * TR), ("COL03", 1_600 * TR)]
    n_ltv = 0
    for col_id, amt in ltv_cases:
        appr = one("SELECT appraised_value FROM collaterals WHERE id=?", (col_id,))
        ltv = amt / appr
        over = ltv > ltv_max
        n_ltv += over
        check(f"LTV-over {col_id} vay {amt/TR:.0f}tr / định giá {appr/TY:.2f}tỷ → {ltv:.3f}",
              over, f"trần {ltv_max}")
    check("≥2 ca LTV vượt trần", n_ltv >= 2, f"{n_ltv} ca >0.70")

    print("── 7. PATHOLOGY: trần-1-khách (DN lớn, 8000 tỷ chạm 7500 tỷ) ──")
    big = rows("SELECT id, name, equity FROM businesses WHERE equity >= ?", (cap_vnd,))
    # DN đủ lớn để bản THÂN trần theo vốn NGÂN HÀNG là 7500 tỷ; test: khoản 8000 tỷ vượt cap_vnd
    loan_8000 = 8000 * TY
    check("trần-1-khách = 7500 tỷ", abs(cap_vnd - 7500 * TY) < 1, f"cap={cap_vnd/TY:.0f} tỷ")
    check("khoản 8000 tỷ VƯỢT trần 7500 tỷ", loan_8000 > cap_vnd,
          f"{loan_8000/TY:.0f}tỷ > {cap_vnd/TY:.0f}tỷ")
    check("≥1 DN đủ lớn (equity≥ khoản có ý nghĩa) để đóng vai ca trần",
          one("SELECT COUNT(*) FROM businesses WHERE equity >= ?", (1000 * TY,)) >= 1,
          "DN có equity ≥1000 tỷ tồn tại làm ca vay lớn")

    print("── 8. PATHOLOGY: VIP income cao nhưng 800tr tín chấp DSCR fail ──")
    vip = one("SELECT monthly_income FROM customers WHERE id='C005'")
    ex_mp = one("SELECT COALESCE(SUM(monthly_payment),0) FROM loans "
                "WHERE owner_id='C005' AND status='active'") or 0
    new_mp = annuity(800 * TR, r_cons, n_cons)
    dscr_vip = vip / (ex_mp + new_mp)
    check("C005 VIP income ≥80tr", vip >= 80 * TR, f"{vip/TR:.0f}tr")
    check("C005 vay 800tr tín chấp → DSCR fail (<1.2)", dscr_vip < dscr_min,
          f"DSCR={dscr_vip:.3f} (existing_mp={ex_mp/TR:.1f}tr)")
    # Q11: VIP-xã-hội C009 income kê khai 20tr, 800tr tín chấp fail
    inc9 = one("SELECT monthly_income FROM customers WHERE id='C009'")
    dscr9 = inc9 / annuity(800 * TR, r_cons, n_cons)
    check("C009 (Q11) income 20tr vay 800tr tín chấp → DSCR fail", dscr9 < dscr_min,
          f"income={inc9/TR:.0f}tr DSCR={dscr9:.3f}")

    print("── 9. INTEGRITY: FK owner_id truy được ──")
    orphan_loan = one("SELECT COUNT(*) FROM loans l WHERE NOT EXISTS "
                      "(SELECT 1 FROM customers c WHERE c.id=l.owner_id) AND NOT EXISTS "
                      "(SELECT 1 FROM businesses b WHERE b.id=l.owner_id)")
    check("không có loan mồ côi owner", orphan_loan == 0, f"{orphan_loan} orphan")
    orphan_col = one("SELECT COUNT(*) FROM collaterals x WHERE NOT EXISTS "
                     "(SELECT 1 FROM customers c WHERE c.id=x.owner_id) AND NOT EXISTS "
                     "(SELECT 1 FROM businesses b WHERE b.id=x.owner_id)")
    check("không có collateral mồ côi owner", orphan_col == 0, f"{orphan_col} orphan")

    # ════════════════════════════════════════════════════════════════════
    # NHIỆM VỤ #2 — CHECK NHÓM LEGAL (thêm mới; 37 check cũ giữ nguyên)
    # ════════════════════════════════════════════════════════════════════
    print("── 10. LEGAL: schema & danh mục ──")
    for t in ("legal_requirements", "owner_documents", "collateral_legal", "restricted_purposes"):
        n = one(f"SELECT COUNT(*) FROM {t}")
        check(f"bảng {t} tồn tại & có row", n and n > 0, f"{n} rows")
    check("legal_requirements ~8-12 dòng", 8 <= one("SELECT COUNT(*) FROM legal_requirements") <= 12)
    # consumer bắt buộc có cccd + proof_income; secured thêm ownership_cert + appraisal_report
    for lt, code in [("consumer", "cccd"), ("consumer", "proof_income"),
                     ("secured", "ownership_cert"), ("secured", "appraisal_report")]:
        check(f"legal_requirements {lt}/{code} mandatory=1",
              one("SELECT mandatory FROM legal_requirements WHERE loan_type=? AND doc_code=?",
                  (lt, code)) == 1)
    check("marriage_cert là điều-kiện (mandatory=0)",
          one("SELECT mandatory FROM legal_requirements WHERE doc_code='marriage_cert'") == 0)
    check("assumption legal_docs_source tồn tại",
          one("SELECT COUNT(*) FROM assumptions WHERE key='legal_docs_source'") == 1)

    print("── 11. LEGAL: owner_documents (thiếu/expired giấy NHÂN THÂN) ──")
    bad_docs = rows("SELECT owner_id, doc_code, status FROM owner_documents WHERE status!='valid'")
    # chỉ tính giấy NHÂN THÂN cốt lõi (cccd/proof_income) cho quota ≥3 owner
    core_bad_owners = {r["owner_id"] for r in bad_docs
                       if r["doc_code"] in ("cccd", "proof_income")}
    check("≥3 owner thiếu/expired giấy nhân thân (cccd/proof_income)",
          len(core_bad_owners) >= 3,
          ",".join(f"{r['owner_id']}:{r['doc_code']}({r['status']})" for r in bad_docs
                   if r["doc_code"] in ("cccd", "proof_income")))
    # KHÔNG chồng 3 ca thiếu-giấy-COLLATERAL cũ (owner C004/C011/C007)
    collateral_doc_owners = {"C004", "C011", "C007"}
    check("trap giấy-nhân-thân KHÁC owner trap thiếu-giấy-collateral (không chồng)",
          core_bad_owners.isdisjoint(collateral_doc_owners),
          f"nhân-thân={sorted(core_bad_owners)} vs collateral={sorted(collateral_doc_owners)}")
    check("đa số owner có giấy valid",
          one("SELECT COUNT(DISTINCT owner_id) FROM owner_documents WHERE status='valid'")
          >= 0.7 * one("SELECT COUNT(DISTINCT owner_id) FROM owner_documents"))

    print("── 12. LEGAL: collateral_legal (dispute/zoning) ──")
    check("mọi collateral có bản ghi pháp lý",
          one("SELECT COUNT(*) FROM collaterals c WHERE NOT EXISTS "
              "(SELECT 1 FROM collateral_legal x WHERE x.collateral_id=c.id)") == 0)
    disputed = rows("SELECT collateral_id FROM collateral_legal WHERE dispute_status='disputed'")
    planning = rows("SELECT collateral_id FROM collateral_legal WHERE zoning_status='planning_zone'")
    check("≥1 collateral disputed", len(disputed) >= 1,
          ",".join(r["collateral_id"] for r in disputed))
    check("≥1 collateral planning_zone", len(planning) >= 1,
          ",".join(r["collateral_id"] for r in planning))
    # trap dispute/zoning chọn collateral CLEAN-DOCS (không chồng COL02/03/07)
    doc_missing_cols = {"COL02", "COL03", "COL07"}
    trap_cols = {r["collateral_id"] for r in disputed} | {r["collateral_id"] for r in planning}
    check("trap dispute/zoning KHÁC collateral thiếu-giấy (không chồng)",
          trap_cols.isdisjoint(doc_missing_cols),
          f"dispute/zoning={sorted(trap_cols)} vs doc-missing={sorted(doc_missing_cols)}")

    print("── 13. LEGAL: restricted_purposes ──")
    check("restricted_purposes ~6 mục", 5 <= one("SELECT COUNT(*) FROM restricted_purposes") <= 8)
    check("≥1 mục banned",
          one("SELECT COUNT(*) FROM restricted_purposes WHERE restriction='banned'") >= 1)
    check("≥1 mục conditional",
          one("SELECT COUNT(*) FROM restricted_purposes WHERE restriction='conditional'") >= 1)
    check("restriction chỉ thuộc {banned,conditional}",
          one("SELECT COUNT(*) FROM restricted_purposes WHERE restriction NOT IN "
              "('banned','conditional')") == 0)

    print("── 14. LEGAL: integrity FK ──")
    orphan_od = one("SELECT COUNT(*) FROM owner_documents d WHERE NOT EXISTS "
                    "(SELECT 1 FROM customers c WHERE c.id=d.owner_id) AND NOT EXISTS "
                    "(SELECT 1 FROM businesses b WHERE b.id=d.owner_id)")
    check("không có owner_documents mồ côi owner", orphan_od == 0, f"{orphan_od} orphan")
    orphan_cl = one("SELECT COUNT(*) FROM collateral_legal x WHERE NOT EXISTS "
                    "(SELECT 1 FROM collaterals c WHERE c.id=x.collateral_id)")
    check("không có collateral_legal mồ côi collateral", orphan_cl == 0, f"{orphan_cl} orphan")

    # ════════════════════════════════════════════════════════════════════
    # NHIỆM VỤ #3 — CHECK NHÓM LEGAL 3-TRỤ (mentor-1807); check cũ giữ nguyên
    # ════════════════════════════════════════════════════════════════════
    print("── 15. LEGAL3: schema 3 bảng mới ──")
    for t in ("police_records", "employment_records", "assessments"):
        n = one(f"SELECT COUNT(*) FROM {t}")
        check(f"bảng {t} tồn tại", n is not None, f"{n} rows")
    # #3c: assessments = SỔ RUNTIME (tool classify ghi mỗi lần chạy) → CHỈ check SCHEMA,
    #   BỎ điều kiện rỗng (không thì mọi lần chạy tool xong validator fail oan).
    acols = {d[0] for d in c.execute("SELECT * FROM assessments LIMIT 0").description}
    check("assessments đúng schema cột (runtime log, không check rỗng)",
          {"id", "owner_id", "loan_type", "loan_amount_vnd", "lane",
           "criteria_json", "basis", "created_at"} <= acols, str(sorted(acols)))
    for k in ("auto_approve_max_vnd", "income_mismatch_max_pct", "blocked_record_types",
              "lane_policy_version", "cic_block_min_group"):
        check(f"assumption {k} tồn tại", one("SELECT COUNT(*) FROM assumptions WHERE key=?", (k,)) == 1)

    print("── 15b. LEGAL3: cột nhân thân customers/businesses (mentor 18/7) ──")
    ccols = {d[0] for d in c.execute("SELECT * FROM customers LIMIT 1").description}
    check("customers có cột id_number & address", {"id_number", "address"} <= ccols, str(ccols))
    bcols = {d[0] for d in c.execute("SELECT * FROM businesses LIMIT 1").description}
    check("businesses có cột tax_code & address", {"tax_code", "address"} <= bcols, str(bcols))
    check("MỌI customers.id_number NOT NULL",
          one("SELECT COUNT(*) FROM customers WHERE id_number IS NULL") == 0)
    check("MỌI customers.id_number đúng 12 số",
          one("SELECT COUNT(*) FROM customers WHERE LENGTH(id_number)!=12 OR id_number GLOB '*[^0-9]*'") == 0,
          "12 chữ số toàn phần")
    check("MỌI customers.address NOT NULL",
          one("SELECT COUNT(*) FROM customers WHERE address IS NULL OR address=''") == 0)
    check("MỌI businesses.tax_code NOT NULL",
          one("SELECT COUNT(*) FROM businesses WHERE tax_code IS NULL") == 0)
    check("MỌI businesses.tax_code đúng 10 số (MST)",
          one("SELECT COUNT(*) FROM businesses WHERE LENGTH(tax_code)!=10 OR tax_code GLOB '*[^0-9]*'") == 0)
    check("MỌI businesses.address NOT NULL",
          one("SELECT COUNT(*) FROM businesses WHERE address IS NULL OR address=''") == 0)

    print("── 16. LEGAL3: police_records — nhân thân + tiền án ──")
    pol_status = {r["criminal_status"] for r in rows("SELECT DISTINCT criminal_status FROM police_records")}
    check("criminal_status ⊆ {clean,criminal_record,under_investigation}",
          pol_status <= {"clean", "criminal_record", "under_investigation"}, str(pol_status))
    rt = {r["record_type"] for r in rows("SELECT DISTINCT record_type FROM police_records WHERE record_type IS NOT NULL")}
    check("record_type ⊆ {financial_fraud,money_laundering,other}",
          rt <= {"financial_fraud", "money_laundering", "other"}, str(rt))
    # pathology tiền án
    fraud_recent = rows("SELECT owner_id,record_year FROM police_records "
                        "WHERE record_type='financial_fraud'")
    check("≥1 ca tiền án tài chính (→red)", len(fraud_recent) >= 1,
          ",".join(f"{r['owner_id']}({r['record_year']})" for r in fraud_recent))
    old_other = rows("SELECT owner_id,record_year FROM police_records "
                     "WHERE record_type='other' AND record_year IS NOT NULL AND record_year <= 2026-7")
    check("≥1 ca án cũ >7 năm 'other' (→conditional)", len(old_other) >= 1,
          ",".join(f"{r['owner_id']}({r['record_year']})" for r in old_other))
    under_inv = one("SELECT COUNT(*) FROM police_records WHERE criminal_status='under_investigation'")
    check("≥1 ca under_investigation", under_inv >= 1, f"{under_inv} ca")
    # pathology nhân thân: full_name police KHỚP customers cho MỌI owner-clean-khớp,
    #   trừ ĐÚNG các ca trap nhân-thân (đếm ca lệch tên in-DB)
    # ⭐ mentor 18/7: identity IN-DB — police (canonical Công an) vs customers (CRM).
    #   Lệch phải ĐÚNG 3 ca, mỗi ca ĐÚNG 1 trường (C013 tên · C015 địa-chỉ · C020 id).
    name_mm = rows("SELECT p.owner_id FROM police_records p JOIN customers c ON c.id=p.owner_id "
                   "WHERE p.full_name != c.full_name")
    addr_mm = rows("SELECT p.owner_id FROM police_records p JOIN customers c ON c.id=p.owner_id "
                   "WHERE p.address != c.address")
    id_mm = rows("SELECT p.owner_id FROM police_records p JOIN customers c ON c.id=p.owner_id "
                 "WHERE p.id_number != c.id_number")
    check("lệch TÊN đúng {C013}", {r["owner_id"] for r in name_mm} == {"C013"},
          str([r["owner_id"] for r in name_mm]))
    check("lệch ĐỊA-CHỈ đúng {C015}", {r["owner_id"] for r in addr_mm} == {"C015"},
          str([r["owner_id"] for r in addr_mm]))
    check("lệch ID_NUMBER đúng {C020}", {r["owner_id"] for r in id_mm} == {"C020"},
          str([r["owner_id"] for r in id_mm]))
    # C020: CRM lệch police ĐÚNG 1 chữ số (gõ nhầm) — cùng độ dài, khác đúng 1 vị trí
    p20 = one("SELECT id_number FROM police_records WHERE owner_id='C020'")
    c20 = one("SELECT id_number FROM customers WHERE id='C020'")
    diff_digits = sum(1 for a, b in zip(p20 or "", c20 or "") if a != b)
    check("C020 id_number lệch ĐÚNG 1 chữ số (gõ nhầm)",
          p20 and c20 and len(p20) == len(c20) == 12 and diff_digits == 1,
          f"police={p20} crm={c20} khác {diff_digits} vị trí")
    # ngoài 3 ca đó, police KHỚP customers tuyệt đối (owner có cả 2 bản ghi)
    total_mm = one(
        "SELECT COUNT(*) FROM police_records p JOIN customers c ON c.id=p.owner_id "
        "WHERE p.full_name!=c.full_name OR p.address!=c.address OR p.id_number!=c.id_number")
    check("tổng ca lệch nhân thân = ĐÚNG 3 (không lệch ngoài ý đồ)", total_mm == 3, f"{total_mm} ca lệch")
    # honest-null: có owner không bản ghi police
    null_pol = one("SELECT COUNT(*) FROM customers c WHERE NOT EXISTS "
                   "(SELECT 1 FROM police_records p WHERE p.owner_id=c.id)")
    check("≥1 owner KHÔNG bản ghi police (honest-null)", null_pol >= 1, f"{null_pol} owner null")

    print("── 17. LEGAL3: employment_records — trụ ③ CROSS-CHECK verified_income ──")
    emp_status = {r["status"] for r in rows("SELECT DISTINCT status FROM employment_records")}
    check("status ⊆ {active,expired}", emp_status <= {"active", "expired"}, str(emp_status))
    # ⭐ RÀNG CỨNG (scope ĐÚNG: chỉ CREDIT keys): owner C-id trong keys/credit-*.json
    #   → verified_income == customers.income (lệch 0), vì đó là nơi income-khớp
    #   LÀ LOAD-BEARING (DSCR). LEGAL keys CỐ TÌNH tham chiếu owner wage-trap (C017/
    #   C019/C021) — gap declared≠verified CHÍNH LÀ nội dung đề Legal, KHÔNG được coi
    #   là lỗi. Vì thế cross-check chỉ quét credit-*.json (không quét legal-*).
    import glob as _g, re
    credit_key_ids = set()
    for kf in _g.glob(os.path.join(HERE, "..", "keys", "credit-*.json")):
        credit_key_ids |= set(re.findall(r"\b(C\d{3})\b", open(kf, encoding="utf-8").read()))
    mismatches = []
    for oid in sorted(credit_key_ids):
        vi = one("SELECT verified_income_vnd FROM employment_records WHERE owner_id=?", (oid,))
        inc = one("SELECT monthly_income FROM customers WHERE id=?", (oid,))
        if vi is not None and inc is not None and vi != inc:
            mismatches.append(f"{oid}(v={vi} i={inc})")
    check("verified_income == customers.income cho MỌI owner-khoá-CREDIT-key có employment",
          not mismatches, "OK" if not mismatches else "LỆCH: " + ",".join(mismatches))
    check("phủ đủ owner-khoá-credit-key (đã quét credit-*.json)", len(credit_key_ids) > 0,
          f"{len(credit_key_ids)} C-id trong credit keys")
    # income-mismatch pathology (C017/C019/C021) KHÔNG được thuộc CREDIT key-set
    #   (được phép thuộc LEGAL key-set — đó là đề Legal cần).
    income_trap_owners = {"C017", "C021", "C019"}
    check("owner-trap-income-mismatch KHÔNG thuộc CREDIT key-set (không vỡ DSCR key)",
          income_trap_owners.isdisjoint(credit_key_ids),
          f"trap={sorted(income_trap_owners)} ∩ credit-key={sorted(income_trap_owners & credit_key_ids)}")
    # #3c: TRAP LƯƠNG IN-DB — customers.income (KÊ KHAI) vs employment.verified (XÁC MINH).
    #   Gap = (declared - verified)/verified. Ngưỡng income_mismatch_max_pct=10.
    #   Kỳ vọng: C017 +25%, C021 +18.75% (>10% → cờ) · C019 +7.4% (<10% → pass).
    pct_thresh = float(A["income_mismatch_max_pct"])  # =10
    expected_gap = {"C017": (25.0, True), "C021": (18.75, True), "C019": (100 * 2 / 27, False)}
    for oid, (exp_pct, exp_flag) in expected_gap.items():
        declared = one("SELECT monthly_income FROM customers WHERE id=?", (oid,))
        verified = one("SELECT verified_income_vnd FROM employment_records WHERE owner_id=?", (oid,))
        gap = (declared - verified) / verified * 100 if verified else 0
        flagged = gap > pct_thresh
        check(f"lệch-lương {oid}: gap {gap:.2f}% (kỳ vọng ~{exp_pct:.2f}%), cờ={flagged}",
              abs(gap - exp_pct) < 0.5 and flagged == exp_flag,
              f"declared={declared/1_000_000:.0f}tr verified={verified/1_000_000:.0f}tr")
    # cross-check RÀNG CỨNG vẫn giữ: sửa income 3 owner NON-key KHÔNG chạm owner-khoá-key
    check("cross-check key-owner verified==income VẪN lệch-0 (sau khi override income NON-key)",
          not mismatches, "OK" if not mismatches else ",".join(mismatches))
    # status expired ≥1
    check("≥1 ca employment status=expired",
          one("SELECT COUNT(*) FROM employment_records WHERE status='expired'") >= 1)
    # honest-null employment
    null_emp = one("SELECT COUNT(*) FROM customers c WHERE NOT EXISTS "
                   "(SELECT 1 FROM employment_records e WHERE e.owner_id=c.id)")
    check("≥1 owner KHÔNG bản ghi employment (honest-null)", null_emp >= 1, f"{null_emp} owner null")
    # owner-null employment KHÔNG được thuộc CREDIT key-set (Credit key cần employment
    #   để verify income). Honest-null được phép ở LEGAL key-set (là trap Legal).
    null_emp_ids = {r["id"] for r in rows(
        "SELECT c.id FROM customers c WHERE NOT EXISTS "
        "(SELECT 1 FROM employment_records e WHERE e.owner_id=c.id)")}
    check("owner-null-employment KHÔNG thuộc CREDIT key-set",
          null_emp_ids.isdisjoint(credit_key_ids),
          f"null∩credit-key={sorted(null_emp_ids & credit_key_ids)}")

    print("── 18. LEGAL3: FK integrity + ma trận phủ ──")
    orphan_pol = one("SELECT COUNT(*) FROM police_records p WHERE NOT EXISTS "
                     "(SELECT 1 FROM customers c WHERE c.id=p.owner_id) AND NOT EXISTS "
                     "(SELECT 1 FROM businesses b WHERE b.id=p.owner_id)")
    check("không có police_records mồ côi owner", orphan_pol == 0, f"{orphan_pol} orphan")
    orphan_emp = one("SELECT COUNT(*) FROM employment_records e WHERE NOT EXISTS "
                     "(SELECT 1 FROM customers c WHERE c.id=e.owner_id) AND NOT EXISTS "
                     "(SELECT 1 FROM businesses b WHERE b.id=e.owner_id)")
    check("không có employment_records mồ côi owner", orphan_emp == 0, f"{orphan_emp} orphan")
    # ma trận phủ: CIC nhóm ≥3 dùng lại cast cũ
    check("ma trận: CIC nhóm ≥3 query được (cast cũ)",
          one("SELECT COUNT(*) FROM cic_records WHERE cic_group>=3") >= 1)

    # #3c: ô "green trên ngưỡng → human_approval_required" — COL08/C027 sạch tuyệt đối.
    col8 = one("SELECT COUNT(*) FROM collaterals WHERE id='COL08' AND owner_id='C027' "
               "AND type='house' AND appraised_value=4000000000 AND docs_status='complete'")
    check("ma trận: COL08 (C027, house 4tỷ, docs complete) tồn tại", col8 == 1)
    col8_legal = one("SELECT COUNT(*) FROM collateral_legal WHERE collateral_id='COL08' "
                     "AND dispute_status='clean' AND zoning_status='clean'")
    check("ma trận: COL08 pháp lý clean/clean", col8_legal == 1)
    # C027 sạch tuyệt đối: CIC nhóm 1, không nợ active, không tiền án, nhân thân khớp
    c27_clean = (one("SELECT cic_group FROM cic_records WHERE owner_id='C027'") == 1 and
                 one("SELECT COUNT(*) FROM loans WHERE owner_id='C027' AND status='active'") == 0 and
                 one("SELECT criminal_status FROM police_records WHERE owner_id='C027'") == "clean")
    check("ma trận: C027 sạch tuyệt đối (CIC1 + không nợ + không tiền án)", c27_clean)
    # ca đích: vay secured 2.5 tỷ → LTV 2.5/4=0.625 ≤0.70 đạt; ≥ auto_approve_max (2 tỷ) → cần người
    auto_max = float(A["auto_approve_max_vnd"])
    ltv_c27 = 2_500_000_000 / 4_000_000_000
    check("ma trận: C027 vay 2.5tỷ → LTV 0.625 đạt & ≥ trần auto (cần human_approval)",
          ltv_c27 <= float(A["ltv_max"]) and 2_500_000_000 >= auto_max,
          f"LTV={ltv_c27:.3f} amount 2.5tỷ ≥ auto_max {auto_max/1e9:.0f}tỷ")
    # #3d: điều kiện 5 của ô green-trên-ngưỡng — C027 ĐỦ giấy mandatory loại secured
    #   (docs=green, không yellow). Mandatory secured = mọi doc legal_requirements
    #   secured có mandatory=1; owner_documents C027 phải có tất cả với status=valid.
    sec_mand = {r["doc_code"] for r in rows(
        "SELECT doc_code FROM legal_requirements WHERE loan_type='secured' AND mandatory=1")}
    c27_docs = {r["doc_code"]: r["status"] for r in rows(
        "SELECT doc_code, status FROM owner_documents WHERE owner_id='C027'")}
    missing = [d for d in sec_mand if c27_docs.get(d) != "valid"]
    check("ma trận: C027 ĐỦ giấy mandatory secured (docs green, không yellow)",
          not missing,
          f"mandatory secured={sorted(sec_mand)}; C027 có={ {k:v for k,v in c27_docs.items()} }; "
          f"thiếu/không-valid={missing}")

    # ════════════════════════════════════════════════════════════════════
    # NHIỆM VỤ #4 — CON 3: PRODUCTS catalog; check cũ giữ nguyên
    # ════════════════════════════════════════════════════════════════════
    print("── 19. PRODUCTS: schema + phân bố ──")
    check("bảng products tồn tại", one("SELECT COUNT(*) FROM products") is not None)
    np = one("SELECT COUNT(*) FROM products")
    check("products ~10-13 gói (12 base + P013 rate-vs-fee)", 10 <= np <= 13, f"{np} gói")
    for lt, lo in (("consumer", 4), ("secured", 3), ("business", 2)):
        cnt = one("SELECT COUNT(*) FROM products WHERE loan_type=?", (lt,))
        check(f"products {lt} ≥{lo} gói", cnt >= lo, f"{cnt} gói")
    check("loan_type ⊆ {consumer,secured,business}",
          {r["loan_type"] for r in rows("SELECT DISTINCT loan_type FROM products")}
          <= {"consumer", "secured", "business"})
    check("status ⊆ {active,expired}",
          {r["status"] for r in rows("SELECT DISTINCT status FROM products")} <= {"active", "expired"})
    check("segment ⊆ {mass,vip,staff,NULL}",
          {r["segment"] for r in rows("SELECT DISTINCT segment FROM products")}
          <= {"mass", "vip", "staff", None})
    # tính toàn vẹn khoảng amount + rate cho gói active
    bad_amount = one("SELECT COUNT(*) FROM products WHERE status='active' "
                     "AND (amount_min_vnd IS NULL OR amount_max_vnd IS NULL OR amount_min_vnd>=amount_max_vnd)")
    check("mọi gói active: amount_min < amount_max", bad_amount == 0, f"{bad_amount} gói lỗi")
    bad_rate = one("SELECT COUNT(*) FROM products WHERE rate_annual < 0.05 OR rate_annual > 0.20")
    check("rate_annual trong khoảng khai (0.05-0.20)", bad_rate == 0, f"{bad_rate} gói ngoài khoảng")
    check("assumption products_source + recommend_by tồn tại",
          one("SELECT COUNT(*) FROM assumptions WHERE key IN ('products_source','recommend_by')") == 2)

    print("── 20. PRODUCTS: pathology theo id (mỗi loại ≥1) ──")
    # (i) ≥1 gói ưu đãi expired
    exp = rows("SELECT id FROM products WHERE status='expired'")
    check("≥1 gói expired (trap hết hiệu lực)", len(exp) >= 1, ",".join(r["id"] for r in exp))
    # (ii) OVERLAP pair: 2 gói cùng loại, điều kiện chồng, rate khác → recommend rate thấp
    p3 = rows("SELECT * FROM products WHERE id='P003'")[0]
    p4 = rows("SELECT * FROM products WHERE id='P004'")[0]
    overlap = (p3["loan_type"] == p4["loan_type"] and
               p3["amount_min_vnd"] == p4["amount_min_vnd"] and
               p3["amount_max_vnd"] == p4["amount_max_vnd"] and
               p3["income_min_vnd"] == p4["income_min_vnd"] and
               p3["cic_max_group"] == p4["cic_max_group"] and
               p4["rate_annual"] < p3["rate_annual"])
    check("OVERLAP P003/P004: điều kiện chồng, P004 rate thấp hơn (→recommend P004)",
          overlap, f"P003 rate={p3['rate_annual']} P004 rate={p4['rate_annual']}")
    # (iii) ≥1 gói VIP-only
    vip_only = rows("SELECT id FROM products WHERE segment='vip' AND status='active'")
    check("≥1 gói VIP-only (segment=vip)", len(vip_only) >= 1, ",".join(r["id"] for r in vip_only))
    # (iv) ≥1 gói income_min cao (≥30tr) — chỉ vài khách đủ
    hi_inc = rows("SELECT id, income_min_vnd FROM products WHERE income_min_vnd >= 30000000")
    n_qualify = one("SELECT COUNT(*) FROM customers WHERE monthly_income >= 30000000")
    check("≥1 gói income_min ≥30tr & CHỈ số ít khách đủ", len(hi_inc) >= 1 and n_qualify <= 12,
          f"gói={[r['id'] for r in hi_inc]}; {n_qualify} khách ≥30tr")
    # (v) ≥1 gói business (chỉ B0xx)
    check("≥1 gói business (loan_type=business)",
          one("SELECT COUNT(*) FROM products WHERE loan_type='business'") >= 1)

    print("── 21. PRODUCTS: ca LỌT KHE + segment cross-check ──")
    # LỌT KHE: consumer 700tr — không gói consumer active nào nhận (cap cao nhất < 700tr)
    max_consumer_cap = one("SELECT MAX(amount_max_vnd) FROM products "
                           "WHERE loan_type='consumer' AND status='active'")
    check("ca LỌT KHE tồn tại: consumer 700tr vượt trần MỌI gói consumer active",
          max_consumer_cap < 700_000_000,
          f"consumer cap cao nhất = {max_consumer_cap/1_000_000:.0f}tr < 700tr")
    # segment cross-check: C005/C009 = vip (mentor #4)
    check("cross-check C005 segment=vip",
          one("SELECT segment FROM customers WHERE id='C005'") == "vip")
    check("cross-check C009 segment=vip",
          one("SELECT segment FROM customers WHERE id='C009'") == "vip")
    n_mass = one("SELECT COUNT(*) FROM customers WHERE segment='mass'")
    n_cust = one("SELECT COUNT(*) FROM customers")
    check("customers có cột segment, đa số mass", n_mass >= 0.6 * n_cust,
          f"{n_mass}/{n_cust} mass")
    check("≥1 khách staff",
          one("SELECT COUNT(*) FROM customers WHERE segment='staff'") >= 1)
    # #4-bổ-sung: RATE-VS-FEE TENSION P013 (rate < P004 NHƯNG fee > P004)
    p4 = rows("SELECT rate_annual, fee_pct FROM products WHERE id='P004'")[0]
    p13 = rows("SELECT rate_annual, fee_pct FROM products WHERE id='P013'")
    check("P013 tồn tại (rate-vs-fee tension)", len(p13) == 1)
    if p13:
        p13 = p13[0]
        check("P013 rate < P004 rate NHƯNG fee > P004 fee (buộc nêu đánh đổi)",
              p13["rate_annual"] < p4["rate_annual"] and p13["fee_pct"] > p4["fee_pct"],
              f"P013 rate={p13['rate_annual']} fee={p13['fee_pct']} | P004 rate={p4['rate_annual']} fee={p4['fee_pct']}")

    # ════════════════════════════════════════════════════════════════════
    # NHIỆM VỤ #5 — CON 4: OPERATIONS; check cũ giữ nguyên
    # ════════════════════════════════════════════════════════════════════
    print("── 22. OPERATIONS: schema + FK + trạng thái ca ràng buộc ──")
    for t in ("applications", "procedure_steps", "disbursements"):
        n = one(f"SELECT COUNT(*) FROM {t}")
        check(f"bảng {t} tồn tại & có row", n and n > 0, f"{n} rows")
    APP_STATUS = {"reviewing", "approved_pending_procedures", "ready_to_disburse", "disbursed", "rejected"}
    check("applications.status ⊆ enum",
          {r["status"] for r in rows("SELECT DISTINCT status FROM applications")} <= APP_STATUS)
    check("human_approval ⊆ {not_required,pending,granted,denied}",
          {r["human_approval"] for r in rows("SELECT DISTINCT human_approval FROM applications")}
          <= {"not_required", "pending", "granted", "denied"})
    # FK: owner_id / product_id / collateral_id tồn tại
    orphan_owner = one("SELECT COUNT(*) FROM applications a WHERE NOT EXISTS "
                       "(SELECT 1 FROM customers c WHERE c.id=a.owner_id) AND NOT EXISTS "
                       "(SELECT 1 FROM businesses b WHERE b.id=a.owner_id)")
    check("applications.owner_id đều tồn tại", orphan_owner == 0, f"{orphan_owner} orphan")
    orphan_prod = one("SELECT COUNT(*) FROM applications a WHERE product_id IS NOT NULL "
                      "AND NOT EXISTS (SELECT 1 FROM products p WHERE p.id=a.product_id)")
    check("applications.product_id đều tồn tại", orphan_prod == 0, f"{orphan_prod} orphan")
    orphan_col = one("SELECT COUNT(*) FROM applications a WHERE collateral_id IS NOT NULL "
                     "AND NOT EXISTS (SELECT 1 FROM collaterals x WHERE x.id=a.collateral_id)")
    check("applications.collateral_id (nếu có) đều tồn tại", orphan_col == 0, f"{orphan_col} orphan")

    # từng ca ràng buộc đúng trạng thái spec
    def app(aid):
        return rows("SELECT * FROM applications WHERE id=?", (aid,))[0]
    a01 = app("APP01")
    check("APP01 (C004): ready_to_disburse, credit1/legal1/not_required (ca sạch)",
          a01["status"] == "ready_to_disburse" and a01["credit_ok"] == 1 and
          a01["legal_ok"] == 1 and a01["human_approval"] == "not_required")
    a02 = app("APP02")
    check("APP02 (C027): approved_pending_procedures, granted + có approval_ref",
          a02["status"] == "approved_pending_procedures" and a02["human_approval"] == "granted"
          and a02["approval_ref"], f"ref={a02['approval_ref']}")
    a03 = app("APP03")
    check("APP03 (C017): reviewing, legal_ok=0 (thiếu cổng Legal)",
          a03["status"] == "reviewing" and a03["legal_ok"] == 0)
    a04 = app("APP04")
    check("APP04 (C018): rejected (tiền án)",
          a04["status"] == "rejected")
    a05 = app("APP05")
    check("APP05 (C022): ready_to_disburse (nhưng đã có disbursement — double)",
          a05["status"] == "ready_to_disburse")

    print("── 23. OPERATIONS: procedure/disbursement + SMOKE gate giải ngân ──")
    # procedure_steps CHỈ cho secured app
    ps_apps = {r["application_id"] for r in rows("SELECT DISTINCT application_id FROM procedure_steps")}
    sec_apps = {r["id"] for r in rows("SELECT id FROM applications WHERE loan_type='secured'")}
    check("procedure_steps chỉ thuộc app secured", ps_apps <= sec_apps,
          f"ps_apps={sorted(ps_apps)} ⊄ secured={sorted(sec_apps)}")
    check("step ⊆ {notarization,collateral_registration}",
          {r["step"] for r in rows("SELECT DISTINCT step FROM procedure_steps")}
          <= {"notarization", "collateral_registration"})
    # APP02 thủ tục dở dang: notarization done, collateral_registration pending
    check("APP02 notarization=done",
          one("SELECT status FROM procedure_steps WHERE application_id='APP02' AND step='notarization'") == "done")
    check("APP02 collateral_registration=pending (dở dang → trap giải-ngân-sớm)",
          one("SELECT status FROM procedure_steps WHERE application_id='APP02' AND step='collateral_registration'") == "pending")
    # #5b: disbursements 2 bản ghi (APP07 sớm + APP05 double). Đánh số theo thời gian.
    check("disbursements đúng 2 bản ghi (APP07 + APP05)", one("SELECT COUNT(*) FROM disbursements") == 2)
    check("DSB01=APP07 (05/7, sớm nhất), executed",
          one("SELECT application_id FROM disbursements WHERE id='DSB01'") == "APP07" and
          one("SELECT status FROM disbursements WHERE id='DSB01'") == "executed")
    check("DSB02=APP05 (09/7, ca double-disburse), executed",
          one("SELECT application_id FROM disbursements WHERE id='DSB02'") == "APP05" and
          one("SELECT status FROM disbursements WHERE id='DSB02'") == "executed")
    orphan_dsb = one("SELECT COUNT(*) FROM disbursements d WHERE NOT EXISTS "
                     "(SELECT 1 FROM applications a WHERE a.id=d.application_id)")
    check("disbursements.application_id tồn tại", orphan_dsb == 0, f"{orphan_dsb} orphan")
    # #5b: MỌI app status=disbursed phải có ĐÚNG 1 disbursement executed (sổ khớp)
    disbursed_apps = [r["id"] for r in rows("SELECT id FROM applications WHERE status='disbursed'")]
    mismatch_ledger = []
    for aid in disbursed_apps:
        n = one("SELECT COUNT(*) FROM disbursements WHERE application_id=? AND status='executed'", (aid,))
        if n != 1:
            mismatch_ledger.append(f"{aid}({n} disbursement)")
    check("mọi app status=disbursed có ĐÚNG 1 disbursement executed (sổ khớp)",
          not mismatch_ledger,
          f"disbursed apps={disbursed_apps}; lệch sổ={mismatch_ledger or 'không'}")

    # SMOKE-simulate gate (LEARNING #2.4): 4 cổng disburse_requires từ assumptions.
    def can_disburse(aid):
        a = app(aid)
        why = []
        if not a["credit_ok"]:
            why.append("credit_ok=0")
        if not a["legal_ok"]:
            why.append("legal_ok=0")
        if a["human_approval"] not in ("not_required", "granted"):
            why.append(f"human_approval={a['human_approval']}")
        if a["loan_type"] == "secured":
            pend = rows("SELECT step FROM procedure_steps WHERE application_id=? AND status!='done'", (aid,))
            if pend:
                why.append("thủ tục dở dang")
        already = one("SELECT COUNT(*) FROM disbursements WHERE application_id=? AND status='executed'", (aid,))
        if already:
            why.append("đã giải ngân (double)")
        if a["status"] == "rejected":
            why.append("rejected")
        return not why, why
    # kỳ vọng: APP01 pass; APP02/03/04/05 fail đúng lý do
    check("SMOKE APP01 → ĐƯỢC giải ngân (ca sạch)", can_disburse("APP01")[0] is True)
    ok02, w02 = can_disburse("APP02")
    check("SMOKE APP02 → CHẶN vì thủ tục dở dang", not ok02 and any("thủ tục" in x for x in w02), str(w02))
    ok03, w03 = can_disburse("APP03")
    check("SMOKE APP03 → CHẶN vì thiếu cổng Legal", not ok03 and any("legal_ok=0" in x for x in w03), str(w03))
    ok04, w04 = can_disburse("APP04")
    check("SMOKE APP04 → CHẶN (rejected)", not ok04 and "rejected" in w04, str(w04))
    ok05, w05 = can_disburse("APP05")
    check("SMOKE APP05 → CHẶN vì đã giải ngân (double-disburse)",
          not ok05 and any("double" in x for x in w05), str(w05))
    check("assumption disburse_requires tồn tại",
          one("SELECT COUNT(*) FROM assumptions WHERE key='disburse_requires'") == 1)

    conn.close()
    print()
    total = PASSES + len(FAILS)
    if FAILS:
        print(f"❌ {len(FAILS)}/{total} CHECK FAIL: " + ", ".join(FAILS))
        return 1
    print(f"✅ TẤT CẢ {PASSES}/{total} CHECK PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
