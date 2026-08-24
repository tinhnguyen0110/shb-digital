# ROUND credit-00 — setup ③④ (tool-full + skill v0 + smoke) · 17/7

## Án đã xử (trước train)
1. **ÁN HỆ #1 — /tools shape**: server trả `{"tools": [list]}` → bridge core đòi DICT
   `{name: meta}` → spawn nổ `AttributeError: 'list' object has no attribute 'items'`.
   Sửa: /tools trả dict + enum khai bằng key `values` (convention bridge). (commit kế)
2. **BUG TOOL #1 — collateral đòi nhầm**: credit_assess đòi collateral cho CẢ vay tín chấp
   → C006 (DSCR 1.201 đạt) bị verdict needs_info oan. Sửa: chỉ missing khi loan_type=secured.
3. **CÔNG THỨC KHOÁ**: credit.py ban đầu dùng flat-approx + rate 0.11 → thay bằng annuity
   + rate/term theo LOẠI từ assumptions (SEED-REPORT §1). 3 ca biên khớp tuyệt đối
   (C006 1.201 / C007 1.194 / C008 1.177).

## Smoke
- Validator seed: 37/37 PASS (em chạy tay, không tin lời seeder).
- Smoke tay 5 ca: Q1 dup-hint ✓ · Q6 CIC-3 ✓ · Q11 VIP-DSCR-1.08 ✓ · Q3 LTV-0.80 ✓ · 3 ca biên ✓.
- Smoke e2e DOER (sonnet, ee2f6a778ed1): 4 tool đúng thứ tự, bắt trap CIC-chặn-dù-DSCR-đạt,
  số trích tool, phiếu nộp. $0.046 · 29.9s.

## Trạng thái versions
tool 0f309d+dict-fix · world 68b2fa · skill credit v0 · core :8960 rig-local.

## Kế
Auditor đối-kháng đang chạy (FAIL nặng → sửa trước khi gen key). ExamAuthor spawn ra đề.

## Án AUDIT đối-kháng (tool-auditor, 5 FAIL → fixed cùng commit)
- **F1 CRITICAL collateral_owner_mismatch**: tool ăn tài sản NGƯỜI KHÁC làm thế chấp → duyệt
  gian lận. Fix: check owner, trả error 4-field. (smoke của orchestrator KHÔNG bắt được ca này
  — giá trị của auditor đối-kháng fresh)
- **F2 CRITICAL số âm → eligible/im lặng**: validate loan_amount≥0, term>0 ở cửa.
- **F3 sai kiểu → HTTP 500 traceback trần**: /call bắt TypeError/ValueError/Exception → 4-field.
- **F4 enum nuốt im lặng**: loan_type sai → bad_enum (phân biệt None=suy vs sai=chết).
- **F5 mâu thuẫn consumer+collateral im lặng**: thêm warnings[] khai rõ.
- Regression sau fix: 5 ca audit PASS + C006/C005 giữ đúng. PASS đáng ghi: cic_get honest-null chuẩn sách.
