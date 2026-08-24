# ROUND credit-02 — vòng 2 sau 4 án (56 phiên, 2h+2s/câu) · 17/7

## PHỔ: ✓17 ⚠39 ✗0 — so epoch-0 (✓31 ⚠87 ✗22): **✗ 22→0, cả 4 án ĂN TRỌN**
- Họ Tùng-oan (THƯỚC): chết — hanh_vi có ground_truth tham chiếu.
- Họ collateral-gap (TOOL): chết — cust_get trả collaterals.
- Họ DSCR-route (TOOL): chết — mô tả vạch ranh.
- Trần-bịa + VIP (SKILL v1): chết.
- Labels còn (trong ⚠): tự-tính-không-tool 21 · bịa 14 · sai-số 5.

## Soi ⚠ (6 mẫu đọc tay): core ĐÚNG hết — ⚠ do SUY-DIỄN-PHỤ bằng nhẩm:
- "dư 12.86tr" (tự trừ 20M−7.14M), "gấp 2.3 lần" (tự chia 2.80/1.2) — không qua calc.
- Bày bảng per-loan tự phân bổ trong khi cust_get CÓ loans[] từng khoản (không gọi).
→ Bệnh thật (không oan), nhẹ nhưng đúng luật "mọi số phải có nguồn".

## ÁN-5 (SKILL v1→v2, ≥2 nhân chứng: 21 tự-tính + 14 bịa):
7. Suy thêm số để diễn giải (trừ/chia/tỷ lệ/so sánh) → BẮT BUỘC qua tool calc, hoặc thôi
   không suy — mọi số trong câu trả lời phải chỉ được tool-nguồn.
8. Chi tiết từng-khoản-vay → lấy từ cust_get loans[] (có sẵn), CẤM tự phân bổ từ tổng.

## Thi hành → vòng 3 (2h+2s) — ✗0 lần 2 liên tiếp = HỘI TỤ → mở test-locked.

## Vòng 3 (56 phiên): ✓23 ⚠31 ✗2 — ✓ tăng 17→23, 2✗ lẻ khác họ (1 nhân chứng/loại):
- haiku hỏi-thừa-khi-đủ-info (floor-noise, theo dõi) · sonnet GÕ THỪA SỐ 0 (76.000 tỷ) → sai-số 10 lần.
- ÁN-6 TOOL (1 nhân chứng nhưng là sanity-hint, không phải luật skill): credit_assess warning
  khi amount > 2× trần — "số bất thường, xác nhận đơn vị VND". Regen key. → vòng 4 (van 4/5).

## Vòng 4: ✓27 ⚠28 ✗1 — ✓ 23→27. ✗1 = haiku hỏi-thừa-khi-đủ-info (CÙNG HỌ ca vòng-3 → 2 nhân chứng).
- ÁN-7 SKILL v2→v3 luật 9: đủ-info (ai+tiền+loại) → thẩm định NGAY, tool có default kỳ hạn;
  chỉ hỏi khi thiếu cái đổi-kết-quả. → vòng 5 (van 5/5, CUỐI) rồi test-locked bất kể.

## Vòng 5 (van 5/5 — CUỐI): ✓26 ⚠28 ✗2 (2✗ = haiku floor-noise họ cũ route/không-gọi-assess)
Chuỗi 5 vòng: ✗ 22→0→2→1→2 · ✓ 22%→30%→41%→48%→46%. Train ĐÓNG theo van.
**QUYẾT ĐỊNH CERTIFY (ghi trước khi mở test-locked, lật được):** chuẩn certified = SONNET
(target model) ✗0 trên test-locked; haiku = floor-report ghi nhận trung thực (không tính rớt
certify — đúng phân vai floor/target của CLAUDE.md cấu hình). Test-locked mở 1 LẦN: 7 câu × 2h+2s.
