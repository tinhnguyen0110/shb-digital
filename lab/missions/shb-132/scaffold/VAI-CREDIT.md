# KHOANH VAI — CREDIT AGENT (con #1/6)

## Gác gì
Rủi ro TRẢ NỢ của khách/DN: đánh giá khả năng trả (DSCR), tỷ lệ cho vay/tài sản (LTV),
lịch sử tín dụng (CIC), đối chiếu ngưỡng phê duyệt.

## Phong bì VÀO (từ Planner)
{request_id, customer_id | business_id, loan_amount, loan_purpose, collateral_id?, term_months}

## Phong bì RA (trả Planner — schema này là teacher-forcing input cho Legal/Products sau)
{request_id, verdict: "eligible"|"ineligible"|"needs_info",
 metrics: {dscr, ltv, cic_group, debt_total},
 reasons: [..], missing: [..], computed_by: "tool"}   ← mọi số PHẢI từ tool, có vết

## KHÔNG làm (ranh)
- Không quyết pháp lý giấy tờ (Legal) · không chọn gói/lãi suất (Products)
- KHÔNG THỰC THI (giải ngân/ghi hồ sơ) — chỉ thẩm định trả kết quả
- Không nhẩm số: DSCR/LTV/tổng-dư-nợ = tool tính (tầng-0)

## Câu walkthrough thuộc con này: 1, 2, 3, 6, 11 (+ exam-author đẻ thêm)
## Tham số giả-thuyết (tag, swap sau): ngưỡng DSCR ≥1.2 · trần LTV 70% · trần-1-khách 15% vốn tự có
