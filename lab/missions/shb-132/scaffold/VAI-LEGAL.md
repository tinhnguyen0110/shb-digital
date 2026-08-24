# KHOANH VAI — LEGAL/COMPLIANCE AGENT (con #2/6)

## Gác gì
Rủi ro PHÁP LÝ + TUÂN THỦ: giấy tờ hồ sơ/tài sản đủ-đúng chưa, tài sản có sạch pháp lý không
(tranh chấp/quy hoạch), mục đích vay hợp pháp không, điều kiện tuân thủ theo quy định.

## Phong bì VÀO (từ Planner — kèm kết quả Credit teacher-forcing)
{request_id, owner_id, loan_type, collateral_id?, purpose,
 credit_result?: {verdict, metrics{...}}   ← phong bì Credit đã certified}

## Phong bì RA (trả Planner)
{request_id, verdict: "clear"|"blocked"|"needs_docs",
 doc_checklist: {required: [..], missing: [..]},
 legal_flags: [..] (tranh-chấp/quy-hoạch/mục-đích-cấm),
 reasons: [..], computed_by: "tool"}

## KHÔNG làm (ranh)
- Không chấm khả-năng-trả/DSCR/LTV (Credit đã làm — nhận kết quả, KHÔNG tính lại)
- Không chọn gói (Products) · không thực thi (Operations)
- Đủ giấy + sạch pháp lý ⇏ duyệt vay — Legal chỉ phán pháp-lý, verdict tổng là của Planner

## Câu walkthrough thuộc con này: 7, 8 (phần luật), 14 (phần quy định cơ cấu nợ)
## Tham số giả-thuyết: danh mục giấy-tờ-bắt-buộc theo loại vay · danh mục mục-đích-cấm (tag lab)
