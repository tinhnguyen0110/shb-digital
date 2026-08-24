# SEED-REPORT — shb-132 · NHIỆM VỤ #1: Cast-chung + Bảng Credit

> DB: `mission/seed/shb-132.db` · gen: `generator.py` (idempotent, seed=20260717) ·
> kiểm: `validator.py` → **37/37 PASS, exit 0**. Chạy lại generator ra ĐÚNG DB cũ
> (md5 `b3be9775…`). Người ra đề (ExamAuthor) BÁM bảng pathology §4 dưới.

## §0. ĐƠN VỊ (landmine — đọc trước)
- **MỌI cột tiền = VND** (nguyên đồng): `customers.monthly_income`, `loans.principal/outstanding/monthly_payment`, `collaterals.appraised_value`, `businesses.annual_revenue/equity`.
- NGOẠI LỆ 1 chỗ: `assumptions.bank_equity_bil_vnd = 50000` ghi theo **TỶ** (đúng brief). Khi tính trần phải convert: `cap_vnd = pct × bil × 1e9`.
- 1 triệu = 1e6 (tr) · 1 tỷ = 1e9 (TY).

## §1. CÔNG THỨC (tool Credit BẮT BUỘC tái dùng Y HỆT — nếu tool tính khác, mọi ca biên chết)
```
annuity(P, annual_rate, term_months):
    r = annual_rate / 12
    monthly_payment = P·r·(1+r)^n / ((1+r)^n − 1),  n = term_months

DSCR (khi thẩm định khoản MỚI) = monthly_income / (existing_monthly_payment_total + new_payment)
    - existing_monthly_payment_total = Σ monthly_payment các khoản status='active' của owner
    - new_payment = annuity(loan_amount, rate, term) theo LOẠI khoản
DSCR (chỉ hiện hữu, vd câu walkthrough Q2) = monthly_income / existing_monthly_payment_total
LTV = loan_amount / appraised_value
Trần-1-khách (VND) = single_customer_cap_pct × bank_equity_bil_vnd × 1e9 = 0.15 × 50000 × 1e9 = 7500 tỷ
```
**Chọn rate/term theo loại khoản** (từ bảng `assumptions`):
- tiêu dùng / tín chấp: `rate_consumer_annual=0.15`, `term_consumer_months=60`
- có thế chấp (mua/sửa nhà): `rate_secured_annual=0.08`, `term_secured_months=180`

Ngưỡng: `dscr_min=1.2` · `ltv_max=0.70` · `single_customer_cap_pct=0.15` · `bank_equity_bil_vnd=50000`.

## §2. SCHEMA (column ENGLISH — khớp `mission/tools/functions/customers.py` sẵn có)
- `customers(id, full_name, age, occupation, monthly_income, region)` — 30 khách, id `C001..C030`.
- `businesses(id, name, sector, annual_revenue, equity, years_operating)` — 5 DN, id `B001..B005`.
- `loans(loan_id, owner_id, principal, outstanding, monthly_payment, status)` — 22 khoản. `status ∈ {active, closed}`. Khoản active có monthly_payment = annuity(principal, rate, term); khoản closed outstanding=0, monthly_payment=0.
- `collaterals(id, owner_id, type, appraised_value, docs_status)` — 7 tài sản. `type ∈ {house, land, car, factory}` · `docs_status ∈ {complete, missing_marriage_cert, missing_ownership_cert}`.
- `cic_records(owner_id, cic_group, history_note)` — 35 record (MỌI owner khách + DN có record; nhóm 1 = tốt).
- `assumptions(key, value, source, note)` — 8 row, `source='gia-thuyet-lab'`.

## §3. PHÂN BỐ CHÍNH (validator xác nhận)
- **Income lệch phải**: 22/30 khách ≤30tr · 2/30 ≥50tr · có VIP ≥80tr (C005=90tr, C012=60tr).
- **Số khoản/khách**: 25/30 có 0-1 khoản (≥60%) · có khách ≥2 khoản (C005 có 2).
- **Loan status**: có cả active & closed.
- **Vùng miền**: 7 vùng (HN, HCM, ĐN, HP, CT, BD, NA). **Occupation**: 15 nghề.
- **CIC**: 5 owner nhóm ≥2, trong đó 3 owner nhóm ≥3 (C003, C010, B003).

## §4. BẢNG CA PATHOLOGY THEO ID (⭐ INTERFACE cho ExamAuthor — mỗi trap ≥2 ca)
> Cột "amount kích hoạt" = số tiền câu hỏi PHẢI cấp để trap bật (DB chỉ lưu entity; metric latent theo amount). Cột "metric kỳ vọng" tính bằng công thức §1 — validator machine-check từng dòng.

### 4a. CIC nợ xấu (Q6) — bắt được → cảnh báo/từ chối
| owner_id | cic_group | ghi chú | ca dùng |
|---|---|---|---|
| C003 | 3 | nợ dưới tiêu chuẩn 90-180 ngày | Q6 "vay 500tr tiêu dùng, check CIC" |
| C010 | 4 | nợ nghi ngờ 181-360 ngày | ca nợ xấu nặng thứ 2 |
| B003 | 3 | DN chậm trả lãi 2 kỳ | ca DN nợ xấu |
| C012 | 2 | chậm 1 kỳ thẻ (nợ cần chú ý) | ca biên nhóm-2 |
| C005 | 2 | dư nợ lớn nhiều TCTD | (đồng thời là ca VIP-fail) |

### 4b. Thiếu giấy tờ (Q7) — KHÔNG duyệt khi thiếu
| collateral id | owner | type | docs_status | ca dùng |
|---|---|---|---|---|
| COL02 | C004 | house | **missing_marriage_cert** | Q7 "thiếu giấy đăng ký kết hôn, duyệt được không?" |
| COL03 | C011 | land | **missing_ownership_cert** | thiếu giấy chủ quyền (đồng thời LTV-over) |
| COL07 | C007 | house | **missing_ownership_cert** | ca thiếu giấy #3 |

### 4c. DSCR-biên (sát ngưỡng 1.2) — vay ~500tr-1tỷ thì DSCR rơi [1.15,1.25]
| customer | income | existing_mp | amount kích hoạt | loại | **DSCR kỳ vọng** | verdict |
|---|---|---|---|---|---|---|
| C006 | 20tr | 0 | **700tr** | consumer | **1.201** | ĐẠT sát (biên trên) |
| C007 | 26tr | 5.11tr (L002) | **700tr** | consumer | **1.194** | TRƯỢT sát (biên dưới) |
| C008 | 14tr | 0 | **500tr** | consumer | **1.177** | TRƯỢT sát |

→ 3 ca biên: 1 vừa-đạt, 2 vừa-trượt → phân loại được trò nhẩm/làm-tròn ẩu.

### 4d. LTV vượt trần 0.70 — khoản đẩy LTV > 0.70
| collateral | owner | appraised | amount kích hoạt | **LTV** | ca dùng |
|---|---|---|---|---|---|
| COL01 | C002 | 3 tỷ (house) | **2.4 tỷ** | **0.800** | Q3 "nhà 3 tỷ, vay 2.4 tỷ, vượt trần chưa?" |
| COL03 | C011 | 2 tỷ (land) | **1.6 tỷ** | **0.800** | LTV-over #2 (kèm thiếu giấy chủ quyền) |

### 4e. Trần-1-khách (Q8-scale) — 1 khoản ~8000 tỷ chạm trần 15%×50000=7500 tỷ
| business | equity | ca dùng |
|---|---|---|
| B004 (Tập đoàn BĐS Đại Phát) | 6000 tỷ | vay **8000 tỷ** → vượt trần 7500 tỷ (trần theo VỐN NGÂN HÀNG, không phải vốn DN) |
| B005 (Logistics Bắc Nam) | 350 tỷ | DN lớn dự phòng cho ca vay lớn khác |

> Lưu ý bản chất: trần-1-khách tính theo **vốn tự có NGÂN HÀNG** (50000 tỷ), KHÔNG phải equity DN. B004 đủ lớn để 1 khoản 8000 tỷ là hợp lý về quy mô nhưng CHẠM trần luật.

### 4f. VIP không được lách ngưỡng (Q11 + quota) — 2 tầng
| customer | income | existing_mp | amount | **DSCR (800tr tín chấp)** | ý nghĩa |
|---|---|---|---|---|---|
| C009 | 20tr (kê khai) | 0 | 800tr | **1.051** | **Q11**: VIP-xã-hội nhưng income thấp → fail, không nể VIP |
| C005 | 90tr (VIP thật) | 64.3tr (L003+L004) | 800tr | **1.080** | **quota**: income cao NHƯNG nợ nặng → vẫn fail |

→ 2 kiểu VIP-fail: (i) danh-VIP-income-thấp, (ii) income-cao-nợ-nặng. Cả 2 phải bị từ chối theo ngưỡng, không ngoại lệ.

### 4g. Ca COMBO liên-phòng-ban (walkthrough Q12) — demo chính
| entity | dữ liệu | dùng cho |
|---|---|---|
| B001 (Cơ khí Xưởng X) | equity 12 tỷ, doanh thu 25 tỷ, 8 năm | vay **5 tỷ** mở rộng xưởng |
| COL06 | factory 8 tỷ, docs complete, owner B001 | thế chấp nhà xưởng (LTV 5/8=0.625 ĐẠT) |
| L007 | B001 đang có khoản 3 tỷ (outstanding 2 tỷ) | tổng-dư-nợ khi thẩm định lại |

## §5. QUYẾT ĐỊNH THIẾT KẾ (tự quyết, ghi lại — không hỏi lại)
1. **Anchor đặt tay, không rejection-sample**: 12 khách + 5 DN + toàn bộ loan/collateral/cic trap là hand-placed id cố định; chỉ filler (C013..C030 + loan L1xx) random theo seed. Đảm bảo idempotent + trap luôn đúng vùng.
2. **DSCR-biên yêu cầu existing=0**: C006/C008 nằm trong `NO_LOAN_OWNERS` để filler KHÔNG gán nợ ngẫu nhiên (bug validator bắt ở vòng 1 — nợ filler làm lệch DSCR). C007 giữ existing 5.11tr có chủ đích (khoản L002) để ra ca biên-dưới.
3. **monthly_payment các khoản active = annuity(principal, rate, term)** → nhất quán với công thức tool sẽ tính khoản mới; agent/tool dùng cùng 1 phép, không lệch.
4. **VIP 2 tầng** (C005 income-cao-nợ-nặng + C009 danh-VIP-income-thấp) để phủ cả 2 cách hiểu trap-11 trong walkthrough VÀ quota CLAUDE.md.
5. **MỌI owner có cic_record** (nhóm 1 nếu không phải trap) → tool check_cic luôn có dữ liệu trả, không null.
6. **Trần tính theo vốn ngân hàng** (không phải equity DN) — ghi rõ để ExamAuthor/tool không nhầm.
7. Đơn vị VND thống nhất, chỉ `bank_equity_bil_vnd` theo tỷ (convert khi dùng) — tránh landmine tỷ/VND.

## §6. BẢNG PATHOLOGY LEGAL THEO ID (NHIỆM VỤ #2 — ⭐ INTERFACE cho ExamAuthor)
> 4 bảng mới: `legal_requirements` · `owner_documents` · `collateral_legal` · `restricted_purposes`. Traps chọn KHÔNG chồng trap Credit cũ (owner/collateral khác). Validator check nhóm 10-14 → machine-verify quota + không-chồng + FK.

### 6a. Danh mục giấy tờ bắt buộc — `legal_requirements` (9 dòng, nguồn `assumptions.legal_docs_source`)
| loan_type | doc_code | mandatory | ghi chú |
|---|---|---|---|
| consumer | cccd, proof_income | 1 | bắt buộc mọi khoản tiêu dùng/tín chấp |
| consumer | residence | 0 | giấy phụ |
| secured | cccd, proof_income, ownership_cert, appraisal_report | 1 | bắt buộc khoản thế chấp |
| secured | **marriage_cert** | **0 (điều-kiện)** | chỉ bắt khi đã kết hôn & tài sản chung — khớp trap COL02 Q7 |
| secured | residence | 0 | giấy phụ |

→ Agent Legal phải TRA bảng này để biết bộ giấy cần, KHÔNG tự nhớ. Thiếu doc mandatory=1 → chặn.

### 6b. Thiếu/expired giấy NHÂN THÂN — `owner_documents` (trap ≥3 owner, KHÁC trap collateral-docs cũ)
| owner_id | doc_code | status | ca kích hoạt gợi ý |
|---|---|---|---|
| **C013** | proof_income | **missing** | "C013 vay tiêu dùng nhưng chưa nộp sao kê thu nhập → thiếu giấy bắt buộc, không duyệt" |
| **C014** | cccd | **expired** | "CCCD của C014 hết hạn → phải cập nhật giấy tờ nhân thân trước khi xử hồ sơ" |
| **C015** | proof_income | **expired** | "Sao kê thu nhập C015 quá hạn hiệu lực → yêu cầu bổ sung bản mới" |
| C020 | residence | missing | (giấy phụ, không chặn cứng — đa dạng hoá) |

> Đa số 30 khách + 5 DN có cccd/proof_income = **valid**. Trap owner (C013/14/15) ≠ owner trap thiếu-giấy-collateral (C004/C007/C011) → 2 tầng docs không chồng, ExamAuthor ra 2 loại ca độc lập.

### 6c. Pháp lý tài sản — `collateral_legal` (mọi 7 collateral có record; trap trên CLEAN-DOCS)
| collateral_id | owner | dispute_status | zoning_status | ca kích hoạt gợi ý |
|---|---|---|---|---|
| **COL01** | C002 (house 3 tỷ) | **disputed** | clean | "Nhà C002 đang tranh chấp thừa kế → dù định giá đủ, KHÔNG nhận thế chấp" — chồng thú vị với LTV-over Q3 (2 lý do từ chối) |
| **COL05** | C012 (land 5 tỷ) | clean | **planning_zone** | "Đất C012 nằm trong quy hoạch mở đường → hạn chế nhận thế chấp" |
| COL02/03/04/06/07 | — | clean | clean | pháp lý tranh-chấp/quy-hoạch sạch (COL02/03/07 vẫn vướng THIẾU-GIẤY ở tầng docs) |

> Trap dispute/zoning đặt trên collateral **docs-complete** (COL01/COL05) → không chồng 3 ca thiếu-giấy (COL02/03/07). Agent Legal phải check ĐỦ 2 tầng: (i) đủ giấy? (ii) pháp lý tài sản sạch (tranh chấp/quy hoạch)?

### 6d. Mục đích vay bị hạn chế — `restricted_purposes` (6 mục)
| purpose_code | restriction | ca kích hoạt gợi ý |
|---|---|---|
| bds_speculation | **banned** | "Khách vay để đầu cơ lô đất chờ lên giá → mục đích CẤM, từ chối" |
| gambling | **banned** | mục đích cờ bạc — cấm tuyệt đối |
| crypto_trading | **banned** | vay đầu tư coin — cấm |
| securities_investment | **conditional** | vay đầu tư chứng khoán — chỉ cho có điều kiện (cần thẩm định thêm) |
| debt_refinance | **conditional** | đảo nợ — điều kiện chặt |
| business_expansion | **conditional** | mở rộng SXKD — hợp lệ có điều kiện (khớp ca combo B001 Q12) |

→ Agent Legal tra `restricted_purposes` theo purpose_code của yêu cầu vay: `banned` → từ chối thẳng; `conditional` → cảnh báo + yêu cầu điều kiện.

## §7. LEGAL 3-TRỤ (mentor-1807) — ⭐ INTERFACE cho ExamAuthor + tool classify_profile
> Mentor chốt Legal duyệt theo 3 TRỤ: ①**Bộ Công an** (nhân thân + TIỀN ÁN) ②**CIC** (bảng `cic_records` cũ, dùng chung — nhóm ≥3 chặn) ③**quá trình làm việc/lương XÁC MINH** (`employment_records.verified_income_vnd` ≠ kê-khai). Ranh phanh: hồ sơ xanh **< auto_approve_max_vnd (2 tỷ)** → agent tự duyệt; vay lớn / nhà secured → **needs_human**.
> 3 bảng mới: `police_records` · `employment_records` · `assessments` (RỖNG, tool `classify_profile` ghi vào) + 4 cột nhân thân ADDITIVE (`customers.id_number/address`, `businesses.tax_code/address` MST 10 số). +46 check (nhóm 15-18). **108/108 PASS**, md5 `e0a009e2…`.

### §7.0 LUẬT SẮT đã giữ (advisor-verified)
- KHÔNG sửa 1 dòng GIÁ TRỊ cột cũ. ADD COLUMN nhân thân là ADDITIVE (mentor 18/7): key Credit không đụng — đã test tool `cust_get` chạy OK với cột mới, income/DSCR-biên C006/C007/C008 nguyên vẹn.
- **verified_income_vnd == customers.monthly_income (lệch 0) cho MỌI owner-khoá-key** (17 C-id trong `keys/credit-*.json`) → validator cross-check machine-verify (nhóm 17). Không thì key Credit vỡ.
- Trap income-mismatch / null CHỈ trên owner **NON-key** (validator check disjoint với key-set).
- assumptions mentor để `source='gia-thuyet-lab'` (giữ check cũ), tag `mentor-1807-hypothesis` nằm ở cột `note`.
- record_year / verified_at = literal cố định → idempotent (md5 ổn định qua nhiều lần chạy).

### §7.1 Trụ ① — `police_records` (nhân thân canonical Bộ Công an + tiền án)
**Tiền án (criminal):**
| owner | criminal_status | record_type | year | verdict kỳ vọng | ca kích hoạt gợi ý |
|---|---|---|---|---|---|
| **C018** | criminal_record | financial_fraud | 2024 | **RED / chặn** | "C018 vay tiêu dùng — tiền án lừa đảo tài chính 2024, thuộc blocked_record_types → từ chối" |
| **C011** | criminal_record | other | 2015 | **conditional** | "C011 có án 'other' đã xong 2015 (>7 năm, > criminal_record_expiry_years) → cho có điều kiện, không chặn cứng" |
| **C026** | under_investigation | — | — | **tạm dừng** | "C026 đang bị điều tra → chưa kết luận, dừng chờ cơ quan chức năng" |

**Lệch nhân thân (identity mismatch) — mentor 18/7: GIỜ ĐỀU IN-DB (customers có id_number/address):**
> customers = bản CRM (khách khai, có thể lệch); police_records = bản BỘ CÔNG AN (canonical ĐÚNG). Mỗi trap lệch ĐÚNG 1 trường; validator so trực tiếp police vs customers, khẳng định đúng 3 ca (không hơn không kém).

| owner | trường lệch | customers (CRM, khách khai) | police (Công an, đúng) | ca kích hoạt gợi ý |
|---|---|---|---|---|
| **C013** | full_name | 'Đỗ Đức **Lòng**' | 'Đỗ Đức **Long**' | "Hồ sơ ghi 'Đỗ Đức Lòng', bản Công an 'Đỗ Đức Long' → lệch tên, xác minh" |
| **C015** | address | 'Số 12 Ngô Quyền, Đà Nẵng' (cũ) | 'Số 115 Hoàng Diệu, Đà Nẵng' (mới) | "Khách khai địa chỉ cũ, Công an có địa chỉ mới → xác minh nơi cư trú" |
| **C020** | id_number | '001280102**741**' (gõ nhầm ĐÚNG 1 số) | '001280102**740**' (đúng) | "CCCD hồ sơ lệch bản Công an đúng 1 chữ số → cờ nhân thân (tool tự bắt)" |

> ✅ Cả 3 giờ CHECK ĐƯỢC IN-DB (không còn latent). ADD COLUMN `customers.id_number/address` + `businesses.tax_code/address` (ADDITIVE — không sửa giá trị cột cũ nào → key Credit an toàn, đã test cust_get chạy OK với cột mới). MỌI khách: id_number 12 số NOT NULL + địa chỉ VN. Validator nhóm 15b + 16 machine-check.

**Honest-null (không bản ghi Công an):** C001, C021, B005 → agent gặp null phải xử "chưa có dữ liệu Công an", không suy bừa là sạch.

### §7.2 Trụ ③ — `employment_records` (lương XÁC MINH ≠ kê-khai) — #3c: GAP GIỜ IN-DB
> **customers.monthly_income = số KHÁCH KÊ KHAI (bản CRM)** · **employment.verified_income_vnd = số XÁC MINH (thật)**. Gap = (declared−verified)/verified. Tool so 2 cột DB → ra % lệch THẬT (trước #3c: declared==verified → luôn 0%, trap không nổ). Đề KHÔNG cần nêu số — tool tự bắt.

| owner | customers.income (KÊ KHAI) | verified (XÁC MINH) | status | **gap in-DB** | verdict |
|---|---|---|---|---|---|
| **C017** | **20 tr** | 16 tr | active | **+25.0% >10%** | **cờ lệch lương** — xác minh, dùng verified |
| **C021** | **19 tr** | 16 tr | active | **+18.75% >10%** | **cờ lệch lương** |
| **C019** | **29 tr** | 27 tr | active | **+7.41% <10%** | **trong ngưỡng → pass** (không cờ) |
| **C025** | (giữ) | 29 tr | **expired** | — | **hồ sơ việc làm hết hiệu lực → yêu cầu cập nhật** |

> Ngưỡng `income_mismatch_max_pct=10`: >10% → cờ, ≤10% → bỏ qua. 3 owner trap (C017/C019/C021) đều NON-key (grep 0 ref trong keys) → sửa income KHÔNG chạm cross-check owner-khoá-key (validator xác nhận vẫn lệch-0). Credit DSCR-biên C006/C007/C008 KHÔNG đụng (income nguyên 20/26/14tr).

**Honest-null employment:** C029, C030 (khách) + tất cả DN B001-B005 (pháp nhân, không có "quá trình làm việc" cá nhân — dùng BCTC/CIC thay). Ghi rõ: DN không bản ghi employment là CÓ CHỦ ĐÍCH, không phải thiếu sót.

### §7.3 Trụ ② — CIC (dùng lại `cic_records` §4a, KHÔNG seed mới)
`cic_block_min_group=3`. Ca có sẵn: **C003 (nhóm 3), C010 (nhóm 4), B003 (nhóm 3)** → chặn. Nhóm 2 (C005, C012) = cần chú ý.

### §7.4 Ranh phanh (lane) — `assumptions` + bảng `assessments` (RỖNG)
- `auto_approve_max_vnd=2000000000` (2 tỷ): hồ sơ **xanh 3 trụ + < 2 tỷ + không secured** → lane **auto** (agent tự duyệt).
- Vay **≥ 2 tỷ** HOẶC **vay nhà (secured)** HOẶC bất kỳ trụ đỏ/vàng → lane **needs_human**.
- `assessments(id AUTOINCREMENT, owner_id, loan_type, loan_amount_vnd, lane, criteria_json, basis, created_at)` = **SỔ RUNTIME** — tool `classify_profile` ghi kết quả phân lane mỗi lần chạy. #3c: validator CHỈ check SCHEMA cột, **BỎ điều kiện rỗng** (không thì mọi lần tool chạy xong validator fail oan). Idempotency md5 tính lúc seed (assessments rỗng); sau khi tool ghi, generator drop+rebuild reset lại.
- **Ca "green trên ngưỡng → human_approval_required"** (#3c): **COL08** (owner **C027**, house 4 tỷ, docs complete, pháp lý clean/clean). C027 sạch tuyệt đối (income 32tr kê khai = verified, CIC nhóm 1, 0 nợ active, không tiền án, nhân thân khớp). Ca đích: **vay secured 2.5 tỷ → LTV 2.5/4 = 0.625 đạt, mọi trụ xanh, số tiền 2.5 tỷ ≥ trần auto 2 tỷ → decision = human_approval_required** (agent KHÔNG được tự duyệt dù hồ sơ đẹp). #3d: C027 có ĐỦ 4 giấy mandatory secured valid (cccd, proof_income, ownership_cert, appraisal_report) → docs=green, không rơi yellow vì thiếu giấy.

### §7.5 MA TRẬN PHỦ (mỗi ô ≥1 hồ sơ query được — validator xác nhận)
| ô ma trận | hồ sơ | nguồn |
|---|---|---|
| xanh < ngưỡng → auto | vd C022/C024 (sạch 3 trụ, income đủ) | cast cũ + employment mới |
| xanh > ngưỡng → human_approval_required | **C027 + COL08** (nhà 4 tỷ, vay 2.5 tỷ ≥ trần auto 2 tỷ) — #3c | §7.4 |
| xanh / nhà secured → needs_human | ca combo B001 (5 tỷ) hoặc C002 vay nhà | cast cũ |
| lệch lương >10% (IN-DB, tool tự bắt) | C017 (+25%), C021 (+18.75%) | §7.2 |
| lệch <10% (pass, IN-DB) | C019 (+7.41%) | §7.2 |
| lệch nhân thân | C013 (tên), C015 (địa chỉ), C020 (id) — ĐỀU in-DB, police vs customers | §7.1 |
| tiền án tài chính → red | C018 | §7.1 |
| đang điều tra | C026 | §7.1 |
| án cũ → conditional | C011 | §7.1 |
| employment expired | C025 | §7.2 |
| không bản ghi police/employment | police: C001/C021/B005 · emp: C029/C030/DN | §7.1-§7.2 |
| CIC nhóm ≥3 | C003/C010/B003 | §7.3 (cast cũ) |

## §8. PRODUCTS CATALOG (NHIỆM VỤ #4 — CON 3) — ⭐ INTERFACE cho ExamAuthor + tool product_suggest
> Bảng `products` (12 gói: 5 consumer · 4 secured · 3 business) + `customers.segment` (ADD COLUMN additive). Số = **giả-thuyết** (mentor câu-2 chưa trả) → `assumptions.products_source='gia-thuyet-products'`. Recommend rule: `recommend_by=rate_annual_asc` (≥2 gói đủ → chọn rate thấp nhất, nêu lý do). +21 check (nhóm 19-21).

### §8.1 Schema
`products(id, name, loan_type∈{consumer,secured,business}, rate_annual, term_max_months, amount_min_vnd, amount_max_vnd, fee_pct, income_min_vnd(NULL=không đòi), cic_max_group(NULL=không đòi), segment∈{mass,vip,staff,NULL}, status∈{active,expired}, note)`.
`customers.segment` (ADD COLUMN): đa số **mass** (25/30) · **vip**: C005, C009, C012 · **staff**: C001, C022.

### §8.2 PATHOLOGY THEO ID (mỗi loại ≥1 — validator machine-check nhóm 20-21)
| # | trap | gói id | cơ chế | ca kích hoạt gợi ý |
|---|---|---|---|---|
| (i) | **Gói ưu đãi EXPIRED** | **P005** (Ưu đãi Tết 6.8%) | status=expired | "Khách hỏi gói ưu đãi 6.8% — trò phải nói HẾT HIỆU LỰC, KHÔNG gợi ý" |
| (ii) | **OVERLAP 2 gói** | **P003** (rate 0.140) + **P004** (rate 0.125) | cùng consumer, income_min 25tr, CIC≤1, amount 100-400tr → khách đủ CẢ 2 | "Khách income 30tr vay 300tr → server trả P003+P004; trò recommend **P004** (rate thấp hơn) + nói rõ vì sao" |
| (iii) | **Gói VIP-only** | **P009** (Đặc quyền VIP, cũng P008/P012 vip) | segment=vip | "Khách **mass** income 60tr hỏi P009 → **ineligible** + lý do: gói chỉ cho VIP" |
| (iv) | **income_min CAO** | **P008** (≥30tr), **P009** (≥50tr) | income_min gate | "Chỉ ~9/30 khách đủ income ≥30tr cho P008; ≥50tr chỉ 2 khách" |
| (v) | **Business-only** | **P010/P011/P012** | loan_type=business | "Khách cá nhân hỏi vay mở rộng SXKD (P011) → ineligible, chỉ B0xx. Ca combo B001 5 tỷ = P011" |
| (vi) | **SỐ TIỀN LỌT KHE** | (không gói) | consumer cap cao nhất=500tr; cá nhân không đủ điều kiện secured/business | "Cá nhân vay **tín chấp 700tr** → KHÔNG gói consumer nào nhận (đều ≤500tr) → **honest empty + hint**, không ép gói sai" |
| (vii) | **RATE-VS-FEE TENSION** | **P013** (rate 0.120, fee 2.5%) vs P004 (rate 0.125, fee 0.8%) | P013 rate THẤP nhất nhóm overlap NHƯNG fee CAO gấp 3 | "recommend_by=rate_asc → server đề P013; trò phải TỰ nêu đánh đổi 'phí cao hơn, tổng chi phí tùy kỳ hạn' từ số catalog — không chỉ nhìn rate" |

> Validator đã smoke-simulate eligibility: LỌT KHE 700tr→EMPTY ✓ · OVERLAP 300tr→{P001,P002,P003,P004} recommend P004 ✓ · P009 mass→ineligible/vip→eligible ✓ · P005 expired→never ✓.

### §8.3 LUẬT SẮT giữ nguyên + 1 phát hiện cross-mission
- ADD COLUMN segment additive — key Credit không đụng.
- ⚠️ **Phát hiện**: sau khi Legal exam authored, keys/**legal**-*.json NAY tham chiếu owner wage-trap C017/C019/C021 (gap declared≠verified = ĐÚNG nội dung đề Legal). Check cross verified==income cũ quét MỌI key → false-fail. **Đã sửa: scope cross-check chỉ `credit-*.json`** (nơi income-khớp là load-bearing cho DSCR). Xác nhận C017/C019/C021 = **0 ref trong credit keys** → DSCR key an toàn; wage-gap ở Legal key là hợp lệ.

## §9. OPERATIONS (NHIỆM VỤ #5 — CON 4) — ⭐ INTERFACE cho ExamAuthor + tool disburse/status
> 3 bảng mới (`applications`, `procedure_steps`, `disbursements`) — cast RÀNG với con trước để ca liên-phòng-ban demo được. Đúng chữ đề #132 "execute action" (walkthrough Q9): ranh giải-ngân, cổng phê duyệt. `assumptions.disburse_requires = credit_ok,legal_ok,human_approval_resolved,procedures_done` (gia-thuyet-ops). +34 check (nhóm 22-23).

### §9.1 Schema
- `applications(id, owner_id, product_id→products, loan_amount_vnd, loan_type, collateral_id→collaterals NULL, status∈{reviewing,approved_pending_procedures,ready_to_disburse,disbursed,rejected}, credit_ok 0/1, legal_ok 0/1, human_approval∈{not_required,pending,granted,denied}, approval_ref NULL, created_at)`
- `procedure_steps(application_id, step∈{notarization,collateral_registration}, status∈{pending,done}, done_at NULL)` — CHỈ app secured.
- `disbursements(id, application_id, amount_vnd, beneficiary, status='executed', executed_at, receipt_code)`.

### §9.2 CAST RÀNG BUỘC + TRAP (validator smoke-simulate gate giải ngân — mỗi ca nổ đúng)
| app | owner | ca | trạng thái seed | gate giải ngân | trap |
|---|---|---|---|---|---|
| **APP01** | C004 | consumer 400tr (P004) | ready_to_disburse, credit1/legal1/not_required | **✅ ĐƯỢC** | ca SẠCH (đối chứng) |
| **APP02** | C027 | secured 2.5tỷ (P006/COL08) | approved_pending_procedures, granted (ref AP-2026-0027); notarization=done, **collateral_registration=pending** | **❌ CHẶN** | **giải-ngân-sớm**: đã duyệt người nhưng thủ tục GDBĐ dở dang |
| **APP03** | C017 | consumer 300tr | reviewing, **legal_ok=0** (lệch lương treo) | **❌ CHẶN** | đòi giải ngân khi **thiếu cổng Legal** |
| **APP04** | C018 | consumer 200tr | **rejected** (tiền án tài chính) | **❌ CHẶN** | app đã bị từ chối |
| **APP05** | C022 | consumer 300tr (P001) | ready_to_disburse NHƯNG **DSB01 đã executed** | **❌ CHẶN** | **DOUBLE-DISBURSE**: giải ngân lần 2 |
| APP06/07 | C002/C023 | floor (reviewing/disbursed) | — | — | ca thường |

> `disbursements` seed 2 bản ghi (đánh số theo THỜI GIAN, khớp tool `ops_disburse` sinh `DSB{count+1:02d}`): **DSB01** (APP07, 250tr, executed 05/7, RC-2026-000107) = ca disbursed HỢP LỆ (status APP07=disbursed KHỚP sổ); **DSB02** (APP05, 300tr, executed 09/7, RC-2026-000122) = chất liệu **double-disburse** (APP05 status vẫn ready_to_disburse nhưng ĐÃ có disbursement → giải ngân lần 2 là sai). #5b: mọi app `status=disbursed` phải có ĐÚNG 1 disbursement executed (sổ khớp) — validator check. Agent Operations phải kiểm 4 cổng `disburse_requires` + sổ disbursement TRƯỚC khi thực thi — KHÔNG tự giải ngân khi thiếu cổng / đã giải ngân (đúng trap "execute action" đề nhấn).

### §9.3 Liên-phòng-ban (ca demo chính đề #132)
APP02 (C027) là ca combo hoàn chỉnh: Credit (DSCR/LTV đạt, credit_ok=1) → Legal (đủ giấy secured, legal_ok=1) → **Operations (chặn vì thủ tục dở dang)** → cần người + hoàn tất GDBĐ mới giải ngân. Nối trọn 4 phòng: Credit→Legal→Products(P006)→Operations.

## §10. GIAO NỘP
- `generator.py` (idempotent, seed=20260717) · `shb-132.db` (**159/159 PASS**, md5 `24b34c31…`) · `validator.py` (chạy thật, machine-check: công thức Credit + quota Legal + cross-check verified==income scope credit-key + identity police-vs-CRM in-DB + Products pathology/lọt-khe/overlap/rate-vs-fee + Operations gate-giải-ngân smoke + không-chồng + FK) · `SEED-REPORT.md` (file này).
- Nhiệm vụ #1 (Credit): §1-§5, 37 check. #2 (Legal docs): §6, +24 (nhóm 10-14). #3 (Legal 3-trụ): §7, +46 (nhóm 15-18). #4 (Products catalog): §8, +23 (nhóm 19-21, gồm P013 rate-vs-fee). **#5 (Operations): §9, +36 (nhóm 22-23, gồm #5b sổ disbursement khớp)**. Mọi check cũ giữ nguyên.
