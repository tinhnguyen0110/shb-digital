# ROUND-products-01 — án auditor Products (18/7, ~32 call, 3 FAIL: 2 CAO 1 nhẹ)

## Án (tầng TOOL cả 3 — ghi trước thi hành)
1. **ÁN-P-F1 (CAO)**: loan_amount_vnd="inf"/"nan" → float() parse OK nhưng JSON-encode vỡ →
   HTTP 500 trần (vi phạm luật không-500). SỬA: math.isfinite() validate đầu hàm → invalid_param.
2. **ÁN-P-F2 (CAO)**: product_list segment lạ ("platinum") → im lặng trả tập segment-NULL,
   không tín hiệu lỗi. SỬA: validate enum segment ∈ {mass, vip, staff} → bad_enum.
3. **ÁN-P-F3 (nhẹ)**: ""-rỗng bất đối xứng (loan_type "" chặn, segment "" thành None).
   SỬA: strip cả 2, rỗng-sau-strip xử như giá trị lạ → bad_enum (đối xứng).
4. **Tie-break rate**: ORDER BY rate_annual, id (deterministic khi trùng rate — đề xuất auditor).

## Note dữ liệu (không án)
- Khách staff (C001/C022) không có gói segment=staff → dùng gói chung. CHỦ ĐÍCH HOÁ: ghi vào
  mô tả product_suggest? — không cần, ineligible reason đã tự khai. Để nguyên, ghi nhận.
- Đường code "khách không bản ghi CIC" chưa test được (30/30 khách có CIC) — path đã review,
  rủi ro thấp, chấp nhận.

## PASS đắt: biên inclusive 2 đầu ±1 ✓ · ma trận so-tay-DB 100% ✓ · expired không bao giờ
xuất hiện trong suggest ✓ · P013 trap hoạt động đúng thiết kế (server rec theo rate, feePct
có sẵn trong response cho trò nêu đánh đổi) ✓ · injection sạch ✓.
