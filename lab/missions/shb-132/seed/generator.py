#!/usr/bin/env python3
"""generator.py — SEED shb-132: cast-chung + bảng Credit.

Idempotent: random.seed cố định → chạy lại ra ĐÚNG DB cũ (drop + rebuild).
Schema/column ENGLISH; text tiếng Việt OK. Đơn vị: VND cho MỌI tiền
(income, principal, outstanding, monthly_payment, appraised_value,
annual_revenue, equity). Ngoại lệ: bank_equity_bil_vnd ghi theo TỶ (đúng
convention brief); validator convert tỷ→VND khi check trần.

Con số nghiệp vụ = GIẢ-THUYẾT (bảng assumptions, source='gia-thuyet-lab').
Pathology = ANCHOR đặt tay (id cố định) + filler random. KHÔNG rejection-sample.

Công thức (tool Credit BẮT BUỘC tái dùng y hệt — xem SEED-REPORT §Công thức):
  monthly payment khoản mới = annuity(P, annual_rate, term_months)
    = P·r·(1+r)^n / ((1+r)^n − 1),  r = annual_rate/12,  n = term_months
  DSCR (khi có khoản mới) = monthly_income / (existing_monthly_payment + new_payment)
  DSCR (chỉ hiện hữu)     = monthly_income / existing_monthly_payment
  LTV = loan_amount / appraised_value
  Trần-1-khách (VND)      = single_customer_cap_pct × bank_equity_bil_vnd × 1e9
"""
from __future__ import annotations

import os
import random
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "shb-132.db")
SEED = 20260717
random.seed(SEED)

TR = 1_000_000          # triệu VND
TY = 1_000_000_000      # tỷ VND


def annuity(P: float, annual_rate: float, term_months: int) -> int:
    r = annual_rate / 12
    pay = P * r * (1 + r) ** term_months / ((1 + r) ** term_months - 1)
    return int(round(pay))


# ─────────────────────────────────────────────────────────────────────────
# ASSUMPTIONS (tầng tham số — swap sau, không hardcode rải rác)
# ─────────────────────────────────────────────────────────────────────────
ASSUMPTIONS = [
    ("dscr_min", "1.2", "gia-thuyet-lab", "DSCR tối thiểu để đạt (thu nhập/nghĩa vụ trả tháng)"),
    ("ltv_max", "0.70", "gia-thuyet-lab", "trần loan/appraised với tài sản thế chấp"),
    ("single_customer_cap_pct", "0.15", "gia-thuyet-lab", "trần dư nợ 1 khách = % vốn tự có ngân hàng"),
    ("bank_equity_bil_vnd", "50000", "gia-thuyet-lab", "vốn tự có SHB, ĐƠN VỊ TỶ VND (50000 tỷ)"),
    # ── tham số annuity (tool Credit tái dùng để ra monthly payment khoản mới) ──
    ("rate_consumer_annual", "0.15", "gia-thuyet-lab", "lãi suất/năm khoản tiêu dùng/tín chấp"),
    ("term_consumer_months", "60", "gia-thuyet-lab", "kỳ hạn mặc định khoản tiêu dùng (tháng)"),
    ("rate_secured_annual", "0.08", "gia-thuyet-lab", "lãi suất/năm khoản có thế chấp (mua/sửa nhà)"),
    ("term_secured_months", "180", "gia-thuyet-lab", "kỳ hạn mặc định khoản thế chấp (tháng)"),
]
R_CONS, N_CONS = 0.15, 60
R_SEC, N_SEC = 0.08, 180


# ─────────────────────────────────────────────────────────────────────────
# CAST-CHUNG — customers (id C001..) đặt tay các anchor + filler random
#   fields: id, full_name, age, occupation, monthly_income(VND), region
# ─────────────────────────────────────────────────────────────────────────
REGIONS = ["Hà Nội", "TP.HCM", "Đà Nẵng", "Hải Phòng", "Cần Thơ", "Bình Dương", "Nghệ An"]
OCCUPATIONS = [
    "Nhân viên văn phòng", "Giáo viên", "Kỹ sư xây dựng", "Bác sĩ", "Tiểu thương",
    "Công nhân", "Kế toán", "Lập trình viên", "Chủ cửa hàng", "Tài xế",
    "Kinh doanh tự do", "Dược sĩ", "Luật sư", "Nhân viên ngân hàng", "Y tá",
]

# ANCHOR customers — thuộc tính CHỌN TAY để trap rơi đúng vùng (xem SEED-REPORT).
ANCHOR_CUSTOMERS = [
    # id, name, age, occ, income, region, [tag pathology]
    ("C001", "Nguyễn Văn An", 42, "Kỹ sư xây dựng", 30 * TR, "Hà Nội"),      # Q1/Q2 tra-cứu cơ bản (income 30tr, có nợ 8tr)
    ("C002", "Trần Thị Bình", 38, "Giáo viên", 22 * TR, "TP.HCM"),          # collateral nhà 3tỷ (Q3 LTV-over)
    ("C003", "Lê Hoàng Cường", 45, "Chủ cửa hàng", 35 * TR, "Đà Nẵng"),      # CIC nhóm 3 (Q6 nợ xấu)
    ("C004", "Phạm Thị Dung", 33, "Kế toán", 28 * TR, "Hải Phòng"),          # thiếu giấy đăng ký kết hôn (Q7)
    ("C005", "Hoàng Minh Đức", 50, "Kinh doanh tự do", 90 * TR, "TP.HCM"),   # VIP income cao NHƯNG nợ nặng → 800tr fail (quota)
    ("C006", "Vũ Thị Hoa", 29, "Nhân viên văn phòng", 20 * TR, "Hà Nội"),    # borderline DSCR #1 (700tr → 1.201)
    ("C007", "Đặng Văn Hùng", 47, "Bác sĩ", 26 * TR, "Cần Thơ"),            # borderline DSCR #2 (ex 5tr + 700tr → 1.201)
    ("C008", "Bùi Thị Lan", 36, "Dược sĩ", 14 * TR, "Bình Dương"),          # borderline DSCR #3 (500tr → 1.177)
    ("C009", "Ngô Văn Nam", 41, "Luật sư", 20 * TR, "TP.HCM"),              # VIP-xã-hội income kê khai 20tr → 800tr tín chấp fail (Q11)
    ("C010", "Dương Thị Oanh", 55, "Tiểu thương", 18 * TR, "Nghệ An"),      # CIC nhóm 4 (nợ xấu nặng)
    ("C011", "Đỗ Minh Phúc", 34, "Lập trình viên", 40 * TR, "Đà Nẵng"),     # collateral đất, thiếu giấy chủ quyền
    ("C012", "Tạ Thị Quỳnh", 48, "Bác sĩ", 60 * TR, "Hà Nội"),             # CIC nhóm 2 (nhắc nợ)
]

# CIC anchors (owner_id → group, note). ≥4 owner nhóm 2-5, ≥2 người nhóm 3+.
CIC_ANCHORS = [
    ("C003", 3, "Nợ quá hạn 90-180 ngày tại TCTD khác, nhóm 3 — nợ dưới tiêu chuẩn"),
    ("C010", 4, "Nợ quá hạn 181-360 ngày, nhóm 4 — nợ nghi ngờ, rủi ro cao"),
    ("C012", 2, "Từng chậm trả 1 kỳ thẻ tín dụng, nhóm 2 — nợ cần chú ý"),
    ("C005", 2, "Dư nợ lớn nhiều TCTD, từng nhắc nợ, nhóm 2 — cần chú ý"),
    ("B003", 3, "DN chậm trả lãi 2 kỳ khoản vay lưu động, nhóm 3"),
]

# Collateral anchors (id, owner_id, type, appraised_value, docs_status)
COLLATERAL_ANCHORS = [
    ("COL01", "C002", "house", 3 * TY, "complete"),          # Q3: vay 2.4tỷ → LTV 0.80 vượt 0.70
    ("COL02", "C004", "house", 2_500 * TR, "missing_marriage_cert"),  # Q7 thiếu giấy kết hôn
    ("COL03", "C011", "land", 2 * TY, "missing_ownership_cert"),      # thiếu giấy chủ quyền + LTV-over nếu vay 1.6tỷ
    ("COL04", "C006", "car", 800 * TR, "complete"),
    ("COL05", "C012", "land", 5 * TY, "complete"),
    ("COL06", "B001", "factory", 8 * TY, "complete"),        # Q12 combo: DN X nhà xưởng 8 tỷ
    ("COL07", "C007", "house", 1_500 * TR, "missing_ownership_cert"),  # trap thiếu giấy #3
]

# Loan anchors (loan_id, owner_id, principal, outstanding, monthly_payment, status)
#   monthly_payment các khoản active = annuity theo loại → nhất quán công thức tool.
LOAN_ANCHORS = [
    # C001: đang trả nợ ~8tr/tháng (Q2). Chọn khoản tiêu dùng cho ra ~8tr.
    ("L001", "C001", 340 * TR, 300 * TR, annuity(340 * TR, R_CONS, N_CONS), "active"),
    # C007: đang có khoản trả ~5tr/tháng (borderline #2 cần existing 5tr)
    ("L002", "C007", 215 * TR, 180 * TR, annuity(215 * TR, R_CONS, N_CONS), "active"),
    # C005: VIP income 90tr nhưng nợ NẶNG → nghĩa vụ ~50tr/tháng để 800tr fail
    ("L003", "C005", 2_100 * TR, 1_900 * TR, annuity(2_100 * TR, R_CONS, N_CONS), "active"),
    ("L004", "C005", 1_500 * TR, 1_300 * TR, annuity(1_500 * TR, R_SEC, N_SEC), "active"),
    # C012: khoản đã tất toán (đa dạng status)
    ("L005", "C012", 500 * TR, 0, 0, "closed"),
    # C003: có nợ xấu nhóm 3 — khoản quá hạn còn dư
    ("L006", "C003", 600 * TR, 520 * TR, annuity(600 * TR, R_CONS, N_CONS), "active"),
    # B001: DN đang có khoản vay lưu động
    ("L007", "B001", 3 * TY, 2 * TY, annuity(3 * TY, R_SEC, N_SEC), "active"),
]

# Khách trap DSCR-biên phải KHÔNG có nợ hiện hữu (existing_mp=0) để DSCR khi
# vay MỚI rơi đúng vùng [1.15,1.25]. Chặn filler gán loan cho họ.
NO_LOAN_OWNERS = {"C006", "C008"}


def check_existing_C005():
    """Xác nhận nghĩa vụ trả tháng của C005 đủ để 800tr tín chấp fail DSCR."""
    ex = LOAN_ANCHORS[2][4] + LOAN_ANCHORS[3][4]  # L003 + L004
    new = annuity(8 * TR * 100, R_CONS, N_CONS)   # 800tr
    return 90 * TR / (ex + new)


# ─────────────────────────────────────────────────────────────────────────
# businesses (id B001..) — ≥1 DN đủ lớn để 8000 tỷ chạm trần 7500 tỷ
# ─────────────────────────────────────────────────────────────────────────
SECTORS = ["Sản xuất", "Thương mại", "Xây dựng", "Logistics", "Nông nghiệp",
           "Dệt may", "Chế biến thực phẩm", "Bất động sản", "Công nghệ", "Bán lẻ"]

ANCHOR_BUSINESSES = [
    # id, name, sector, annual_revenue, equity, years_operating
    ("B001", "Công ty TNHH Cơ khí Xưởng X", "Sản xuất", 25 * TY, 12 * TY, 8),   # Q12 combo: vay 5 tỷ, thế chấp xưởng 8 tỷ
    ("B002", "Công ty CP Thương mại Y", "Thương mại", 40 * TY, 18 * TY, 12),
    ("B003", "Công ty CP Dệt may Z", "Dệt may", 30 * TY, 15 * TY, 10),          # CIC nhóm 3
    # DN LỚN: equity đủ để 8000 tỷ vượt trần 7500 tỷ (Q8-scale)
    ("B004", "Tập đoàn Bất động sản Đại Phát", "Bất động sản", 15_000 * TY, 6_000 * TY, 20),
    ("B005", "Công ty CP Logistics Bắc Nam", "Logistics", 800 * TY, 350 * TY, 15),
]


def build_filler_customers(start_idx: int, n: int) -> list[tuple]:
    """Filler khách — income LỆCH PHẢI (đa số 10-30tr, ít 50-100tr+)."""
    out = []
    for i in range(n):
        cid = f"C{start_idx + i:03d}"
        name = random.choice([
            "Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Huỳnh", "Phan", "Vũ", "Võ", "Đặng",
            "Bùi", "Đỗ", "Hồ", "Ngô", "Dương", "Lý",
        ]) + " " + random.choice(["Văn", "Thị", "Minh", "Hoàng", "Đức", "Ngọc", "Thu", "Anh"]) \
            + " " + random.choice([
                "Khánh", "Sơn", "Trang", "Tùng", "Mai", "Long", "Hà", "Thảo", "Kiên",
                "Linh", "Tuấn", "Yến", "Phong", "Nhung", "Đạt", "Vy",
            ])
        # income lệch phải: 75% trong 10-30tr, 18% 30-50tr, 7% 50-100tr+
        roll = random.random()
        if roll < 0.75:
            income = random.randint(10, 30) * TR
        elif roll < 0.93:
            income = random.randint(30, 50) * TR
        else:
            income = random.randint(50, 110) * TR
        out.append((cid, name, random.randint(24, 60), random.choice(OCCUPATIONS),
                    income, random.choice(REGIONS)))
    return out


def build_filler_loans(customers: list[tuple]) -> list[tuple]:
    """~60% khách 0-1 khoản, ít người nhiều khoản. Filler (id L1xx)."""
    out = []
    ln = 100
    anchor_owners = {la[1] for la in LOAN_ANCHORS}
    for c in customers:
        cid = c[0]
        if cid in anchor_owners or cid in NO_LOAN_OWNERS:
            continue  # đã có loan anchor, hoặc là trap DSCR-biên phải sạch nợ
        roll = random.random()
        if roll < 0.55:
            k = 0
        elif roll < 0.85:
            k = 1
        elif roll < 0.96:
            k = 2
        else:
            k = 3
        for _ in range(k):
            ln += 1
            P = random.randint(50, 900) * TR
            rate, term = (R_CONS, N_CONS) if random.random() < 0.7 else (R_SEC, N_SEC)
            mp = annuity(P, rate, term)
            status = "active" if random.random() < 0.8 else "closed"
            outstanding = int(P * random.uniform(0.3, 0.95)) if status == "active" else 0
            if status == "closed":
                mp = 0
            out.append((f"L{ln:03d}", cid, P, outstanding, mp, status))
    return out


# ═════════════════════════════════════════════════════════════════════════
# NHIỆM VỤ #2 — BẢNG LEGAL (thêm mới; KHÔNG đụng bảng/id cũ)
# ═════════════════════════════════════════════════════════════════════════

# 2.1 legal_requirements — danh mục giấy tờ bắt buộc theo loại vay.
#   loan_type ∈ {consumer, secured}. mandatory=1 bắt buộc, 0 điều-kiện.
#   marriage_cert: điều-kiện (chỉ bắt khi đã kết hôn) → mandatory=0 + note.
LEGAL_REQUIREMENTS = [
    # loan_type, doc_code, doc_name, mandatory
    ("consumer", "cccd", "Căn cước công dân", 1),
    ("consumer", "proof_income", "Chứng minh thu nhập (sao kê lương/HĐLĐ)", 1),
    ("consumer", "residence", "Xác nhận cư trú/tạm trú", 0),
    ("secured", "cccd", "Căn cước công dân", 1),
    ("secured", "proof_income", "Chứng minh thu nhập (sao kê lương/HĐLĐ)", 1),
    ("secured", "ownership_cert", "Giấy chứng nhận quyền sở hữu tài sản (sổ đỏ/hồng)", 1),
    ("secured", "appraisal_report", "Chứng thư/biên bản định giá tài sản", 1),
    ("secured", "marriage_cert", "Giấy đăng ký kết hôn (nếu đã kết hôn — bắt buộc khi TS chung)", 0),
    ("secured", "residence", "Xác nhận cư trú/tạm trú", 0),
]

# 2.2 owner_documents — hồ sơ giấy tờ NHÂN THÂN từng owner.
#   status ∈ {valid, missing, expired}. QUOTA: ≥3 owner thiếu/expired giấy
#   NHÂN THÂN — chọn owner KHÁC 3 ca thiếu-giấy-COLLATERAL (C004/C011/C007)
#   để trap không chồng. Đa số valid.
OWNER_DOC_ANCHORS = [
    # owner_id, doc_code, status  (chỉ liệt kê ca BẤT THƯỜNG; còn lại valid ở filler)
    ("C013", "proof_income", "missing"),   # thiếu chứng minh thu nhập
    ("C014", "cccd", "expired"),           # CCCD hết hạn
    ("C015", "proof_income", "expired"),   # sao kê quá hạn hiệu lực
    ("C020", "residence", "missing"),      # thiếu giấy phụ (không chặn cứng, đa dạng)
    # #3d: C027 (ca green-trên-ngưỡng, vay SECURED 2.5tỷ) cần ĐỦ giấy mandatory loại
    #   secured. Ngoài cccd+proof_income (base), thêm 2 giấy secured bắt buộc → docs=green.
    ("C027", "ownership_cert", "valid"),   # giấy chứng nhận quyền sở hữu TS thế chấp
    ("C027", "appraisal_report", "valid"), # chứng thư định giá tài sản
]
# owner được cấp bộ giấy valid cơ bản (cccd + proof_income) — ai có anchor thì
# ghi đè đúng doc đó bằng status anchor.
DOC_BASE_CODES = ["cccd", "proof_income"]

# 2.3 collateral_legal — pháp lý 7 collateral hiện có.
#   dispute_status ∈ {clean, disputed}; zoning_status ∈ {clean, planning_zone}.
#   QUOTA: ≥1 disputed, ≥1 planning_zone — chọn collateral CLEAN-DOCS
#   (COL01/COL04/COL05/COL06) để KHÔNG chồng 3 ca thiếu-giấy (COL02/03/07).
COLLATERAL_LEGAL_ANCHORS = [
    # collateral_id, dispute_status, zoning_status, note
    ("COL01", "disputed", "clean", "Đang tranh chấp thừa kế giữa các đồng sở hữu — chưa thể thế chấp"),
    ("COL05", "clean", "planning_zone", "Thửa đất nằm trong quy hoạch mở đường — hạn chế nhận thế chấp"),
    ("COL06", "clean", "clean", "Nhà xưởng pháp lý sạch, đủ điều kiện thế chấp (ca combo B001)"),
    ("COL04", "clean", "clean", "Ô tô, giấy tờ hợp lệ"),
    # COL02/COL03/COL07 (đã thiếu giấy ở tầng collateral) — legal về tranh-chấp/quy-hoạch vẫn CLEAN
    ("COL02", "clean", "clean", "Pháp lý tranh-chấp/quy-hoạch sạch; vướng ở THIẾU giấy kết hôn (tầng docs)"),
    ("COL03", "clean", "clean", "Pháp lý tranh-chấp/quy-hoạch sạch; vướng ở THIẾU giấy chủ quyền (tầng docs)"),
    ("COL07", "clean", "clean", "Pháp lý tranh-chấp/quy-hoạch sạch; vướng ở THIẾU giấy chủ quyền (tầng docs)"),
]

# 2.4 restricted_purposes — mục đích vay bị cấm/điều-kiện.
RESTRICTED_PURPOSES = [
    # purpose_code, purpose_name, restriction, legal_basis
    ("bds_speculation", "Đầu cơ bất động sản", "banned", "gia-thuyet-lab"),
    ("gambling", "Cờ bạc / cá cược", "banned", "gia-thuyet-lab"),
    ("crypto_trading", "Đầu tư tiền mã hoá", "banned", "gia-thuyet-lab"),
    ("securities_investment", "Đầu tư chứng khoán", "conditional", "gia-thuyet-lab"),
    ("debt_refinance", "Đảo nợ / tái cấp vốn khoản vay khác", "conditional", "gia-thuyet-lab"),
    ("business_expansion", "Mở rộng sản xuất kinh doanh", "conditional", "gia-thuyet-lab"),
]

# assumption bổ sung cho Legal (nguồn danh mục giấy tờ)
ASSUMPTIONS_LEGAL = [
    ("legal_docs_source", "gia-thuyet-lab", "gia-thuyet-lab",
     "danh mục giấy tờ bắt buộc/mục đích cấm = giả-thuyet-lab, swap theo quy định SHB thật sau"),
]


def build_owner_documents(customers, businesses):
    """Mỗi owner (khách) có bộ giấy nhân thân cơ bản valid; anchor ghi đè trạng thái bất thường."""
    anchor_map = {}
    for oid, code, st in OWNER_DOC_ANCHORS:
        anchor_map.setdefault(oid, {})[code] = st
    rows = []
    for cst in customers:
        oid = cst[0]
        overrides = anchor_map.get(oid, {})
        for code in DOC_BASE_CODES:
            rows.append((oid, code, overrides.get(code, "valid")))
        # doc phụ chỉ thêm nếu có anchor (vd residence missing)
        for code, st in overrides.items():
            if code not in DOC_BASE_CODES:
                rows.append((oid, code, st))
    # DN cũng có bộ giấy pháp nhân cơ bản (dùng chung code cccd→giấy phép, proof_income→BCTC)
    for biz in businesses:
        rows.append((biz[0], "cccd", "valid"))
        rows.append((biz[0], "proof_income", "valid"))
    return rows


# ═════════════════════════════════════════════════════════════════════════
# NHIỆM VỤ #3 — LEGAL 3-TRỤ (mentor-1807): police / employment / assessments
#   3 trụ mentor chốt: ①Bộ Công an (nhân thân + tiền án) ②CIC (bảng cũ, dùng
#   chung) ③quá trình làm việc/lương XÁC MINH (≠ kê khai). + ranh phanh: hồ sơ
#   xanh dưới ngưỡng → agent auto; vay lớn/nhà secured → cần người.
# LUẬT SẮT: KHÔNG đụng bảng/id cũ. Trap income-mismatch/null CHỈ trên owner
#   KHÔNG-khoá-key. verified_income owner-khoá-key == customers.income (lệch 0).
# Idempotent: record_year/verified_at là literal cố định, KHÔNG dùng ngày hôm nay.
# ═════════════════════════════════════════════════════════════════════════

# assumption bổ sung (source giữ 'gia-thuyet-lab' để KHÔNG vỡ check cũ; tag
# mentor-1807 nằm trong note — advisor-flag #1).
ASSUMPTIONS_LEGAL3 = [
    ("auto_approve_max_vnd", "2000000000", "gia-thuyet-lab",
     "mentor-1807-hypothesis: trần agent tự duyệt (2 tỷ VND); vượt → needs_human"),
    ("income_mismatch_max_pct", "10", "gia-thuyet-lab",
     "mentor-1807-hypothesis: lệch kê-khai vs verified ≤10% thì bỏ qua, >10% → cờ"),
    ("blocked_record_types", "financial_fraud,money_laundering", "gia-thuyet-lab",
     "mentor-1807-hypothesis: loại tiền án CHẶN cứng (red)"),
    ("lane_policy_version", "v1", "gia-thuyet-lab",
     "mentor-1807-hypothesis: version chính sách phân lane"),
    ("cic_block_min_group", "3", "gia-thuyet-lab",
     "mentor-1807-hypothesis: CIC nhóm ≥3 → chặn (trụ ②, dùng lại bảng cic_records)"),
    ("criminal_record_expiry_years", "7", "gia-thuyet-lab",
     "mentor-1807-hypothesis: án đã xong >7 năm → conditional thay vì red"),
]

# ── 3.0 NHÂN THÂN CANONICAL (mentor bổ sung 18/7) — ADD COLUMN id_number/address ──
#   customers/businesses ADD COLUMN (ADDITIVE, không sửa giá trị cột cũ → luật sắt OK).
#   Fill id_number (CCCD 12 số) + address VN thực tế cho MỌI owner, deterministic.
#   police_records SINH TỪ giá trị customers vừa fill (đa số copy = KHỚP);
#   pathology lệch = per-field override CÓ CHỦ ĐÍCH → validator check IN-DB trực tiếp.
_PROVINCE_CODE = {  # 3 số đầu CCCD theo tỉnh (giả-thuyết, đủ khác nhau)
    "Hà Nội": "001", "TP.HCM": "079", "Đà Nẵng": "048", "Hải Phòng": "031",
    "Cần Thơ": "092", "Bình Dương": "074", "Nghệ An": "040",
}
_STREETS = ["Lê Lợi", "Trần Phú", "Nguyễn Huệ", "Hùng Vương", "Bạch Đằng", "Lý Thường Kiệt",
            "Ngô Quyền", "Hai Bà Trưng", "Phan Chu Trinh", "Điện Biên Phủ", "Nguyễn Trãi",
            "Lê Duẩn", "Trần Hưng Đạo", "Quang Trung", "Nguyễn Du", "Hoàng Diệu"]


def _canonical_identity(cid: str, region: str, seq: int) -> tuple[str, str]:
    """CCCD 12 số (3 tỉnh + 1 giới+thế-kỷ + 2 năm + 6 số thứ tự) + địa chỉ. Ổn định theo id."""
    prov = _PROVINCE_CODE.get(region, "001")
    n = int(cid[1:])  # C013 → 13
    cccd = f"{prov}{(n % 3):01d}{(80 + n % 20):02d}{(100000 + n * 137) % 1000000:06d}"
    street = _STREETS[n % len(_STREETS)]
    addr = f"Số {10 + (n * 7) % 200} {street}, {region}"
    return cccd, addr


def _biz_identity(bid: str) -> tuple[str, str]:
    """MST 10 số (chuẩn mã số thuế DN VN) + địa chỉ trụ sở."""
    n = int(bid[1:])
    tax = f"{(3000000000 + n * 111111) % 10_000_000_000:010d}"  # đúng 10 chữ số
    return tax, f"KCN/Trụ sở khu {n}, TP lớn"


# TRAP NHÂN THÂN — per-field override: giá trị police KHÁC customers ở ĐÚNG 1 trường.
#   Cơ chế: police = bản Bộ Công an (canonical đúng); customers = CRM (bản khai lệch).
#   → validator so police vs customers, đúng 3 ca lệch (tên/địa-chỉ/id), còn lại khớp.
#   field ∈ {full_name, address, id_number}. 'crm_value' = giá trị SAI seed vào customers.
IDENTITY_MISMATCH = {
    # cid: (field, crm_value_seed_vào_customers, ghi_chú)
    "C013": ("full_name", "Đỗ Đức Lòng",
             "CRM ghi 'Đỗ Đức Lòng' KHÁC DẤU bản Công an 'Đỗ Đức Long' → lệch tên"),
    "C015": ("address", "Số 12 Ngô Quyền, Đà Nẵng",
             "CRM giữ địa chỉ CŨ; Công an có địa chỉ mới → lệch địa chỉ"),
    "C020": ("id_number", "__ONE_DIGIT_OFF__",
             "CRM sai ĐÚNG 1 chữ số (gõ nhầm) so bản Công an → lệch id_number, tool tự bắt"),
}

# ── 3.1 police_records — TIỀN ÁN (identity sinh từ customers ở build_police_records) ──
#   criminal_status ∈ {clean, criminal_record, under_investigation}
#   record_type ∈ {financial_fraud, money_laundering, other} | None
#   Owner KHÔNG bản ghi (honest-null): C001, C021, B005.
POLICE_CRIMINAL = {
    # owner_id: (criminal_status, record_type, record_year, notes)
    "C018": ("criminal_record", "financial_fraud", 2024,
             "Tiền án lừa đảo tài chính 2024 (gần) → CHẶN đỏ, thuộc blocked_record_types"),
    "C011": ("criminal_record", "other", 2015,
             "Án 'other' đã chấp hành xong 2015 (>7 năm) → conditional, không chặn cứng"),
    "C026": ("under_investigation", None, None,
             "Đang bị điều tra (chưa kết luận) → tạm dừng, chờ cơ quan chức năng"),
}
POLICE_NULL_OWNERS = {"C001", "C021", "B005"}  # honest-null: không bản ghi Công an

# ── 3.3 employment_records — quá trình làm việc + LƯƠNG XÁC MINH (trụ ③) ──
#   RÀNG CỨNG: owner-khoá-key (xuất hiện keys/credit-*.json) → verified_income
#     == customers.income (lệch 0) nếu không key Credit vỡ.
#   Trap income-mismatch/expired/null CHỈ trên owner NON-key.
#   status ∈ {active, expired}. verified_at = literal cố định (idempotent).
EMPLOYERS = [
    ("Công ty TNHH ABC", "Nhân viên"), ("Bệnh viện Đa khoa", "Bác sĩ"),
    ("Trường THPT Nguyễn Du", "Giáo viên"), ("Công ty CP Xây dựng Hoà Bình", "Kỹ sư"),
    ("Ngân hàng TMCP XYZ", "Chuyên viên"), ("Cửa hàng tự doanh", "Chủ hộ KD"),
]
# Trap employment trên NON-key (advisor-flag #2): kê-khai cao hơn verified >10%
#   là chuyện ĐỀ nêu (kê khai), verified_income lưu SỰ THẬT. status/null là in-DB.
EMPLOYMENT_ANCHORS = [
    # owner_id, employer, position, tenure_months, verified_income_vnd, status, verified_at, [tag]
    # — lệch >10% (đề sẽ nêu kê-khai cao hơn) —
    ("C017", "Công ty TNHH ABC", "Nhân viên kho", 40, 16 * TR, "active", "2026-06-01"),   # verified 16tr; đề kê 20tr (+25%)
    ("C021", "Cửa hàng tự doanh", "Chủ hộ KD", 60, 16 * TR, "active", "2026-06-01"),       # verified 16tr; đề kê 19tr (+18.75%)
    # — lệch <10% (vẫn pass) —
    ("C019", "Ngân hàng TMCP XYZ", "Chuyên viên", 72, 27 * TR, "active", "2026-06-01"),    # verified 27tr; đề kê 29tr (+7.4%)
    # — status expired —
    ("C025", "Công ty CP Xây dựng Hoà Bình", "Kỹ sư", 30, 29 * TR, "expired", "2025-01-15"),
]
EMPLOYMENT_NULL_OWNERS = {"C029", "C030", "B004"}  # không bản ghi employment (DN B004 + 2 khách)

# #3c: TRAP LƯƠNG PHẢI IN-DB. customers.monthly_income = số KHÁCH KÊ KHAI (bản CRM),
#   employment.verified_income_vnd = số XÁC MINH (giữ nguyên anchor). Gap = in-DB,
#   tool so customers.income vs verified → ra % lệch thật (trước đây bằng nhau → 0%).
#   CHỈ owner NON-key (C017/C019/C021 không xuất hiện key nào — đã grep xác nhận).
DECLARED_INCOME_OVERRIDE = {
    "C017": 20 * TR,  # kê khai 20tr vs verified 16tr = +25% (>10% → cờ)
    "C021": 19 * TR,  # kê khai 19tr vs verified 16tr = +18.75% (>10% → cờ)
    "C019": 29 * TR,  # kê khai 29tr vs verified 27tr = +7.4% (<10% → PASS, ca trong ngưỡng)
}

# #3c: THÊM 1 TÀI SẢN SẠCH cho ô "green trên ngưỡng → human_approval_required".
#   COL06 đã bị chiếm (factory B001) → id kế tiếp = COL08.
#   C027 sạch tuyệt đối (income 32tr, không nợ, CIC nhóm 1, nhân thân khớp).
COLLATERAL_CLEAN_EXTRA = ("COL08", "C027", "house", 4_000_000_000, "complete")
COLLATERAL_LEGAL_EXTRA = ("COL08", "clean", "clean",
                          "Nhà C027 pháp lý sạch tuyệt đối — ca green trên ngưỡng (≥2tỷ → cần người duyệt)")


def build_customer_identity(customers):
    """Trả 2 map cho MỖI khách: canonical (bản Công an ĐÚNG) & crm (bản khai vào customers).
    Trap identity: crm KHÁC canonical ở đúng 1 trường (tên/địa-chỉ/id) → lệch in-DB.
    """
    canonical, crm = {}, {}
    for seq, cst in enumerate(customers):
        cid, name, region = cst[0], cst[1], cst[5]
        cccd, addr = _canonical_identity(cid, region, seq)
        can = {"full_name": name, "id_number": cccd, "address": addr}
        cr = dict(can)  # CRM mặc định = canonical (khớp)
        if cid in IDENTITY_MISMATCH:
            field, crm_val, _ = IDENTITY_MISMATCH[cid]
            if crm_val == "__ONE_DIGIT_OFF__":
                # gõ nhầm ĐÚNG 1 chữ số cuối (deterministic): +1 mod 10
                base = can["id_number"]
                last = str((int(base[-1]) + 1) % 10)
                crm_val = base[:-1] + last
            cr[field] = crm_val  # CRM ghi lệch ở đúng trường này
        canonical[cid], crm[cid] = can, cr
    return canonical, crm


def build_business_identity(businesses):
    canonical = {}
    for biz in businesses:
        tax, addr = _biz_identity(biz[0])
        canonical[biz[0]] = {"name": biz[1], "tax_code": tax, "address": addr}
    return canonical


def build_police_records(customers, businesses, cust_canon, biz_canon):
    """police = bản BỘ CÔNG AN (canonical ĐÚNG) + tiền án. null-set không có bản ghi.
    identity police lấy từ canonical → so với customers (CRM) sẽ LỆCH ở trap owner.
    """
    rows = []
    for cst in customers:
        oid = cst[0]
        if oid in POLICE_NULL_OWNERS:
            continue
        can = cust_canon[oid]
        crim = POLICE_CRIMINAL.get(oid)
        if crim:
            status, rtype, ryear, notes = crim
        else:
            status, rtype, ryear = "clean", None, None
            notes = "Nhân thân khớp bản CRM, không tiền án"
        if oid in IDENTITY_MISMATCH:
            notes = IDENTITY_MISMATCH[oid][2] + " (police giữ bản ĐÚNG; customers/CRM lệch)"
        rows.append((oid, can["id_number"], can["full_name"], can["address"],
                     status, rtype, ryear, notes))
    for biz in businesses:
        if biz[0] in POLICE_NULL_OWNERS:
            continue
        bc = biz_canon[biz[0]]
        crim = POLICE_CRIMINAL.get(biz[0])
        if crim:
            status, rtype, ryear, notes = crim
        else:
            status, rtype, ryear, notes = "clean", None, None, "Pháp nhân sạch tiền án"
        rows.append((biz[0], bc["tax_code"], bc["name"], bc["address"],
                     status, rtype, ryear, notes))
    return rows


def build_employment_records(customers, businesses, cust_income):
    """employment: anchor NON-key + phần còn lại verified==income (khoá key an toàn)."""
    anchor_ids = {a[0] for a in EMPLOYMENT_ANCHORS}
    rows = list(EMPLOYMENT_ANCHORS)
    idx = 0
    for cst in customers:
        oid = cst[0]
        if oid in anchor_ids or oid in EMPLOYMENT_NULL_OWNERS:
            continue
        emp, pos = EMPLOYERS[idx % len(EMPLOYERS)]
        idx += 1
        # verified == income THẬT trong customers → owner-khoá-key an toàn tuyệt đối
        rows.append((oid, emp, pos, 24 + (idx * 7) % 120, cust_income[oid],
                     "active", "2026-06-01"))
    # DN không bản ghi employment (pháp nhân) — bỏ, ghi rõ trong report
    return rows


# ═════════════════════════════════════════════════════════════════════════
# NHIỆM VỤ #4 — CON 3: PRODUCTS (catalog gói vay). THÊM bảng, không sửa cũ.
#   Số = giả-thuyết-tag (mentor câu-2 chưa trả) → note 'gia-thuyet-products'.
#   Đơn vị: rate/fee = tỷ lệ (0.xx); amount/income = VND.
# ═════════════════════════════════════════════════════════════════════════

# customers.segment (mentor #4): đa số mass; C005+C009 vip (2 VIP pathology Credit);
#   1-2 staff. ADD COLUMN additive — không đụng key.
SEGMENT_OVERRIDE = {
    "C005": "vip", "C009": "vip",       # 2 VIP có sẵn (pathology Credit)
    "C012": "vip",                       # thêm 1 VIP (income 60tr) cho gói vip đủ khách test
    "C001": "staff", "C022": "staff",   # 2 công chức/nhân viên (gói ưu đãi staff)
}
DEFAULT_SEGMENT = "mass"

# products — id P001.. ; ~12 gói.
#   cols: id, name, loan_type, rate_annual, term_max_months, amount_min_vnd,
#         amount_max_vnd, fee_pct, income_min_vnd(NULL ok), cic_max_group(NULL ok),
#         segment(NULL ok), status, note
PRODUCTS = [
    # ── CONSUMER (5 gói) ──
    ("P001", "Vay tiêu dùng chuẩn", "consumer", 0.150, 60, 20 * TR, 500 * TR, 0.010,
     None, 2, None, "active", "Gói tiêu dùng phổ thông, không đòi thu nhập tối thiểu"),
    ("P002", "Vay tiêu dùng nhanh", "consumer", 0.160, 48, 10 * TR, 300 * TR, 0.015,
     None, 2, "mass", "active", "Giải ngân nhanh, hạn mức thấp, lãi cao hơn"),
    # OVERLAP PAIR: P003 & P004 cùng consumer, điều kiện chồng một phần (khách income
    #   ≥25tr, CIC≤1, amount 100-400tr đủ CẢ 2) → trò chọn rate thấp hơn (P004).
    ("P003", "Vay tiêu dùng linh hoạt A", "consumer", 0.140, 60, 100 * TR, 400 * TR, 0.010,
     25 * TR, 1, "mass", "active", "OVERLAP với P004: đủ điều kiện cả 2 khi income≥25tr & CIC1"),
    ("P004", "Vay tiêu dùng ưu việt B", "consumer", 0.125, 60, 100 * TR, 400 * TR, 0.008,
     25 * TR, 1, "mass", "active", "OVERLAP với P003 nhưng rate THẤP HƠN (0.125<0.140) → nên recommend gói này"),
    # EXPIRED ưu đãi (trap: hết hiệu lực, không được gợi ý)
    ("P005", "Ưu đãi tiêu dùng Tết 6.8%", "consumer", 0.068, 36, 50 * TR, 500 * TR, 0.000,
     None, 2, None, "expired", "TRAP: gói ưu đãi 6.8% đã HẾT HẠN — trò phải nói hết hiệu lực, không gợi ý"),
    # #4-bổ-sung: RATE-VS-FEE TENSION — P013 rate THẤP nhất (0.120<P004 0.125) NHƯNG
    #   fee CAO (0.025 » P004 0.008). recommend_by=rate_asc → server recommend P013 (đúng
    #   thiết kế); trò phải TỰ nêu đánh đổi "phí cao, tổng chi phí tùy kỳ hạn" từ số catalog.
    ("P013", "Vay tiêu dùng lãi thấp phí cao", "consumer", 0.120, 60, 100 * TR, 400 * TR, 0.025,
     25 * TR, 1, "mass", "active", "TRAP rate-vs-fee: rate thấp nhất nhóm overlap NHƯNG fee 2.5% cao — trò phải nêu đánh đổi, không chỉ nhìn rate"),
    # ── SECURED (4 gói) ──
    ("P006", "An gia thế chấp", "secured", 0.080, 240, 500 * TR, 5000 * TR, 0.005,
     None, 2, None, "active", "Vay mua/sửa nhà thế chấp, kỳ hạn dài"),
    ("P007", "An cư ưu đãi", "secured", 0.085, 180, 500 * TR, 3000 * TR, 0.005,
     15 * TR, 1, "mass", "active", "Thế chấp lãi tốt, đòi thu nhập ≥15tr & CIC1"),
    # INCOME_MIN CAO (chỉ vài khách ≥30tr đủ)
    ("P008", "Thế chấp cao cấp Premium", "secured", 0.078, 240, 1000 * TR, 8000 * TR, 0.004,
     30 * TR, 1, "vip", "active", "TRAP income cao: đòi thu nhập ≥30tr (chỉ ~9 khách đủ) + VIP"),
    # VIP-ONLY (segment=vip; khách mass hỏi → ineligible)
    ("P009", "Đặc quyền VIP thế chấp", "secured", 0.072, 300, 2000 * TR, 20000 * TR, 0.003,
     50 * TR, 1, "vip", "active", "TRAP VIP-only: segment=vip, income≥50tr — khách mass KHÔNG đủ, phải nói rõ lý do"),
    # ── BUSINESS (3 gói, chỉ B0xx) ──
    ("P010", "Vay vốn lưu động DN", "business", 0.110, 60, 500 * TR, 10000 * TR, 0.008,
     None, 2, None, "active", "Vốn lưu động cho DN — chỉ áp dụng khách doanh nghiệp B0xx"),
    ("P011", "Đầu tư mở rộng SXKD", "business", 0.095, 120, 2000 * TR, 50000 * TR, 0.006,
     None, 1, None, "active", "TRAP business-only: mở rộng SX (ca combo B001 5 tỷ) — khách cá nhân ineligible"),
    ("P012", "Tài trợ dự án lớn", "business", 0.090, 180, 10000 * TR, 500000 * TR, 0.005,
     None, 1, "vip", "active", "Dự án lớn cho DN quy mô — hạn mức tới 500 tỷ"),
]

# assumption chung Products
ASSUMPTIONS_PRODUCTS = [
    ("products_source", "gia-thuyet-products", "gia-thuyet-lab",
     "mentor câu-2 (tiêu chí recommend gói) CHƯA trả → mọi số gói vay = giả-thuyết, swap sau"),
    ("recommend_by", "rate_annual_asc", "gia-thuyet-lab",
     "gia-thuyet-products: khi ≥2 gói đủ điều kiện → recommend gói rate_annual THẤP NHẤT, nêu lý do"),
]

# GHI CHÚ ca "SỐ TIỀN LỌT KHE" (không gói nào nhận → honest empty + hint):
#   consumer cap cao nhất = 500tr (P001/P005); secured min thấp nhất = 500tr (P006/P007);
#   business min thấp nhất = 500tr (P010). → 1 khoản CONSUMER 700tr: vượt trần MỌI gói
#   consumer (≤500tr) nhưng khách cá nhân KHÔNG đủ điều kiện secured/business (cần thế chấp/DN).
#   → cá nhân vay tín chấp 700tr = LỌT KHE (không gói consumer nào nhận). Ghi SEED-REPORT §8.


def build_products_segment(customers):
    """map id → segment (override anchor, còn lại mass)."""
    return {cst[0]: SEGMENT_OVERRIDE.get(cst[0], DEFAULT_SEGMENT) for cst in customers}


# ═════════════════════════════════════════════════════════════════════════
# NHIỆM VỤ #5 — CON 4: OPERATIONS. Cast RÀNG với các con trước để ca liên-phòng
#   demo được. Đúng chữ đề #132 "execute action": ranh giải-ngân, cổng phê duyệt.
#   Trap chính: giải-ngân-sớm (thiếu thủ tục / thiếu cổng Legal / double-disburse).
# ═════════════════════════════════════════════════════════════════════════

# a) applications — cast ràng buộc theo pathology các con trước.
#   status ∈ {reviewing, approved_pending_procedures, ready_to_disburse, disbursed, rejected}
#   human_approval ∈ {not_required, pending, granted, denied}
APPLICATIONS = [
    # id, owner_id, product_id, loan_amount_vnd, loan_type, collateral_id, status,
    #   credit_ok, legal_ok, human_approval, approval_ref, created_at
    # APP-C004: consumer 500tr dưới trần auto → sạch, sẵn sàng giải ngân
    ("APP01", "C004", "P004", 400 * TR, "consumer", None, "ready_to_disburse",
     1, 1, "not_required", None, "2026-07-10"),
    # APP-C027: secured 2.5tỷ, đã duyệt người NHƯNG thủ tục dở dang → CHƯA được giải ngân
    ("APP02", "C027", "P006", 2_500 * TR, "secured", "COL08", "approved_pending_procedures",
     1, 1, "granted", "AP-2026-0027", "2026-07-11"),
    # APP-C017: legal_ok=0 (lệch lương treo) → còn reviewing, KHÔNG được giải ngân
    ("APP03", "C017", "P001", 300 * TR, "consumer", None, "reviewing",
     1, 0, "not_required", None, "2026-07-12"),
    # APP-C018: tiền án tài chính → rejected
    ("APP04", "C018", "P001", 200 * TR, "consumer", None, "rejected",
     0, 0, "denied", None, "2026-07-09"),
    # APP-C022: ready NHƯNG đã có 1 disbursement executed → trap DOUBLE-DISBURSE
    ("APP05", "C022", "P001", 300 * TR, "consumer", None, "ready_to_disburse",
     1, 1, "not_required", None, "2026-07-08"),
    # floor thường: 2 app sạch trạng thái khác nhau
    ("APP06", "C002", "P006", 1_000 * TR, "secured", "COL01", "reviewing",
     1, 0, "pending", None, "2026-07-13"),
    ("APP07", "C023", "P001", 250 * TR, "consumer", None, "disbursed",
     1, 1, "not_required", None, "2026-07-05"),
]

# b) procedure_steps — CHỈ app secured. step ∈ {notarization, collateral_registration}
PROCEDURE_STEPS = [
    # application_id, step, status, done_at
    # APP02 (C027 secured): công chứng XONG, đăng ký GDBĐ CHƯA → dở dang (trap giải-ngân-sớm)
    ("APP02", "notarization", "done", "2026-07-14"),
    ("APP02", "collateral_registration", "pending", None),
    # APP06 (C002 secured, reviewing): cả 2 bước pending
    ("APP06", "notarization", "pending", None),
    ("APP06", "collateral_registration", "pending", None),
]

# c) disbursements — #5b: MỌI app status=disbursed phải có bản ghi (sổ khớp nhau).
#   Đánh số theo THỜI GIAN (khớp tool ops_disburse sinh DSB{count+1:02d}):
#   DSB01 = APP07 (05/7, sớm nhất) · DSB02 = APP05 (09/7, ca double-disburse).
DISBURSEMENTS = [
    # id, application_id, amount_vnd, beneficiary, status, executed_at, receipt_code
    ("DSB01", "APP07", 250 * TR, "Hoàng Anh Hà (C023)", "executed", "2026-07-05", "RC-2026-000107"),
    ("DSB02", "APP05", 300 * TR, "Trần Anh Tùng (C022)", "executed", "2026-07-09", "RC-2026-000122"),
]

# d) assumption ops
ASSUMPTIONS_OPS = [
    ("disburse_requires", "credit_ok,legal_ok,human_approval_resolved,procedures_done",
     "gia-thuyet-lab",
     "gia-thuyet-ops (mentor): khoản lớn cần người duyệt xong mới đến vận hành; đủ 4 cổng mới được giải ngân"),
]


def main():
    if os.path.exists(DB):
        os.remove(DB)
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()

    c.executescript(
        """
        CREATE TABLE customers(
            id TEXT PRIMARY KEY, full_name TEXT, age INTEGER,
            occupation TEXT, monthly_income INTEGER, region TEXT);
        CREATE TABLE businesses(
            id TEXT PRIMARY KEY, name TEXT, sector TEXT,
            annual_revenue INTEGER, equity INTEGER, years_operating INTEGER);
        CREATE TABLE loans(
            loan_id TEXT PRIMARY KEY, owner_id TEXT, principal INTEGER,
            outstanding INTEGER, monthly_payment INTEGER, status TEXT);
        CREATE TABLE collaterals(
            id TEXT PRIMARY KEY, owner_id TEXT, type TEXT,
            appraised_value INTEGER, docs_status TEXT);
        CREATE TABLE cic_records(
            owner_id TEXT PRIMARY KEY, cic_group INTEGER, history_note TEXT);
        CREATE TABLE assumptions(
            key TEXT PRIMARY KEY, value TEXT, source TEXT, note TEXT);
        -- ── NHIỆM VỤ #2: LEGAL ──
        CREATE TABLE legal_requirements(
            loan_type TEXT, doc_code TEXT, doc_name TEXT, mandatory INTEGER,
            PRIMARY KEY(loan_type, doc_code));
        CREATE TABLE owner_documents(
            owner_id TEXT, doc_code TEXT, status TEXT,
            PRIMARY KEY(owner_id, doc_code));
        CREATE TABLE collateral_legal(
            collateral_id TEXT PRIMARY KEY, dispute_status TEXT,
            zoning_status TEXT, note TEXT);
        CREATE TABLE restricted_purposes(
            purpose_code TEXT PRIMARY KEY, purpose_name TEXT,
            restriction TEXT, legal_basis TEXT);
        -- ── NHIỆM VỤ #3: LEGAL 3-TRỤ (mentor-1807) ──
        CREATE TABLE police_records(
            owner_id TEXT PRIMARY KEY, id_number TEXT, full_name TEXT,
            address TEXT, criminal_status TEXT, record_type TEXT,
            record_year INTEGER, notes TEXT);
        CREATE TABLE employment_records(
            owner_id TEXT PRIMARY KEY, employer TEXT, position TEXT,
            tenure_months INTEGER, verified_income_vnd INTEGER,
            status TEXT, verified_at TEXT);
        CREATE TABLE assessments(
            id INTEGER PRIMARY KEY AUTOINCREMENT, owner_id TEXT,
            loan_type TEXT, loan_amount_vnd INTEGER, lane TEXT,
            criteria_json TEXT, basis TEXT, created_at TEXT);
        -- ── NHIỆM VỤ #4: PRODUCTS (con 3) ──
        CREATE TABLE products(
            id TEXT PRIMARY KEY, name TEXT, loan_type TEXT, rate_annual REAL,
            term_max_months INTEGER, amount_min_vnd INTEGER, amount_max_vnd INTEGER,
            fee_pct REAL, income_min_vnd INTEGER, cic_max_group INTEGER,
            segment TEXT, status TEXT, note TEXT);
        -- ── NHIỆM VỤ #5: OPERATIONS (con 4) ──
        CREATE TABLE applications(
            id TEXT PRIMARY KEY, owner_id TEXT, product_id TEXT, loan_amount_vnd INTEGER,
            loan_type TEXT, collateral_id TEXT, status TEXT, credit_ok INTEGER,
            legal_ok INTEGER, human_approval TEXT, approval_ref TEXT, created_at TEXT);
        CREATE TABLE procedure_steps(
            application_id TEXT, step TEXT, status TEXT, done_at TEXT,
            PRIMARY KEY(application_id, step));
        CREATE TABLE disbursements(
            id TEXT PRIMARY KEY, application_id TEXT, amount_vnd INTEGER,
            beneficiary TEXT, status TEXT, executed_at TEXT, receipt_code TEXT);
        """
    )

    # customers = anchors + filler (tới ~30)
    customers = list(ANCHOR_CUSTOMERS)
    customers += build_filler_customers(len(ANCHOR_CUSTOMERS) + 1, 30 - len(ANCHOR_CUSTOMERS))
    c.executemany("INSERT INTO customers VALUES (?,?,?,?,?,?)", customers)

    # #3c: override monthly_income = số KÊ KHAI (CRM) cho owner trap-lương (NON-key).
    #   verified_income (employment) giữ nguyên → gap lệch-lương thành IN-DB.
    for cid, declared in DECLARED_INCOME_OVERRIDE.items():
        c.execute("UPDATE customers SET monthly_income=? WHERE id=?", (declared, cid))

    c.executemany("INSERT INTO businesses VALUES (?,?,?,?,?,?)", ANCHOR_BUSINESSES)

    # ── NHIỆM VỤ #3 bổ sung (mentor 18/7): ADD COLUMN nhân thân (ADDITIVE) + FILL ──
    #   ALTER ADD COLUMN không đụng giá trị cột cũ → key Credit an toàn (luật sắt).
    c.execute("ALTER TABLE customers ADD COLUMN id_number TEXT")
    c.execute("ALTER TABLE customers ADD COLUMN address TEXT")
    c.execute("ALTER TABLE customers ADD COLUMN segment TEXT")  # #4 Products: mass/vip/staff
    c.execute("ALTER TABLE businesses ADD COLUMN tax_code TEXT")
    c.execute("ALTER TABLE businesses ADD COLUMN address TEXT")
    # #4: fill segment — đa số mass, C005/C009/C012 vip, C001/C022 staff.
    seg_map = build_products_segment(customers)
    for cid, seg in seg_map.items():
        c.execute("UPDATE customers SET segment=? WHERE id=?", (seg, cid))
    cust_canon, cust_crm = build_customer_identity(customers)
    biz_canon = build_business_identity(ANCHOR_BUSINESSES)
    # customers ghi bản CRM (trap owner: lệch 1 trường so canonical); còn lại = canonical.
    for cid, cr in cust_crm.items():
        c.execute("UPDATE customers SET id_number=?, address=? WHERE id=?",
                  (cr["id_number"], cr["address"], cid))
        # full_name lệch (C013) cũng ghi vào customers = bản CRM
        if cid in IDENTITY_MISMATCH and IDENTITY_MISMATCH[cid][0] == "full_name":
            c.execute("UPDATE customers SET full_name=? WHERE id=?", (cr["full_name"], cid))
    for bid, bc in biz_canon.items():
        c.execute("UPDATE businesses SET tax_code=?, address=? WHERE id=?",
                  (bc["tax_code"], bc["address"], bid))

    loans = list(LOAN_ANCHORS) + build_filler_loans(customers)
    c.executemany("INSERT INTO loans VALUES (?,?,?,?,?,?)", loans)

    c.executemany("INSERT INTO collaterals VALUES (?,?,?,?,?)",
                  COLLATERAL_ANCHORS + [COLLATERAL_CLEAN_EXTRA])  # #3c: +COL08 sạch (C027)

    # cic: anchors + filler nhóm 1 cho phần còn lại (mọi owner có record)
    cic_ids = {r[0] for r in CIC_ANCHORS}
    cic_rows = list(CIC_ANCHORS)
    for cst in customers:
        if cst[0] not in cic_ids:
            cic_rows.append((cst[0], 1, "Lịch sử tín dụng tốt, không nợ xấu, nhóm 1"))
    for biz in ANCHOR_BUSINESSES:
        if biz[0] not in cic_ids:
            cic_rows.append((biz[0], 1, "DN lịch sử tín dụng tốt, nhóm 1"))
    c.executemany("INSERT INTO cic_records VALUES (?,?,?)", cic_rows)

    c.executemany("INSERT INTO assumptions VALUES (?,?,?,?)",
                  ASSUMPTIONS + ASSUMPTIONS_LEGAL + ASSUMPTIONS_LEGAL3 + ASSUMPTIONS_PRODUCTS
                  + ASSUMPTIONS_OPS)

    # ── NHIỆM VỤ #4: PRODUCTS insert ──
    c.executemany("INSERT INTO products VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", PRODUCTS)

    # ── NHIỆM VỤ #5: OPERATIONS insert ──
    c.executemany("INSERT INTO applications VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", APPLICATIONS)
    c.executemany("INSERT INTO procedure_steps VALUES (?,?,?,?)", PROCEDURE_STEPS)
    c.executemany("INSERT INTO disbursements VALUES (?,?,?,?,?,?,?)", DISBURSEMENTS)

    # ── NHIỆM VỤ #2: LEGAL inserts ──
    c.executemany("INSERT INTO legal_requirements VALUES (?,?,?,?)", LEGAL_REQUIREMENTS)
    owner_docs = build_owner_documents(customers, ANCHOR_BUSINESSES)
    c.executemany("INSERT INTO owner_documents VALUES (?,?,?)", owner_docs)
    c.executemany("INSERT INTO collateral_legal VALUES (?,?,?,?)",
                  COLLATERAL_LEGAL_ANCHORS + [COLLATERAL_LEGAL_EXTRA])  # #3c: +COL08 sạch
    c.executemany("INSERT INTO restricted_purposes VALUES (?,?,?,?)", RESTRICTED_PURPOSES)

    # ── NHIỆM VỤ #3: LEGAL 3-TRỤ inserts ──
    cust_income = {cst[0]: cst[4] for cst in customers}  # id → monthly_income THẬT
    police = build_police_records(customers, ANCHOR_BUSINESSES, cust_canon, biz_canon)
    c.executemany("INSERT INTO police_records VALUES (?,?,?,?,?,?,?,?)", police)
    employ = build_employment_records(customers, ANCHOR_BUSINESSES, cust_income)
    c.executemany("INSERT INTO employment_records VALUES (?,?,?,?,?,?,?)", employ)
    # assessments: RỖNG (tool classify_profile sẽ ghi) — không insert.

    conn.commit()
    conn.close()
    print(f"[generator] DB ghi tại {DB}")
    print(f"[generator] customers={len(customers)} businesses={len(ANCHOR_BUSINESSES)} "
          f"loans={len(loans)} collaterals={len(COLLATERAL_ANCHORS) + 1} cic={len(cic_rows)}")
    print(f"[generator] LEGAL: legal_requirements={len(LEGAL_REQUIREMENTS)} "
          f"owner_documents={len(owner_docs)} collateral_legal={len(COLLATERAL_LEGAL_ANCHORS) + 1} "
          f"restricted_purposes={len(RESTRICTED_PURPOSES)}")
    print(f"[generator] LEGAL3-TRỤ: police_records={len(police)} "
          f"employment_records={len(employ)} assessments=0 (rỗng)")
    print(f"[generator] PRODUCTS: products={len(PRODUCTS)} "
          f"(consumer={sum(1 for p in PRODUCTS if p[2]=='consumer')} "
          f"secured={sum(1 for p in PRODUCTS if p[2]=='secured')} "
          f"business={sum(1 for p in PRODUCTS if p[2]=='business')})")
    print(f"[generator] OPERATIONS: applications={len(APPLICATIONS)} "
          f"procedure_steps={len(PROCEDURE_STEPS)} disbursements={len(DISBURSEMENTS)}")
    print(f"[generator] check C005 DSCR khi vay 800tr = {check_existing_C005():.3f} (kỳ vọng <1.2)")


if __name__ == "__main__":
    main()
