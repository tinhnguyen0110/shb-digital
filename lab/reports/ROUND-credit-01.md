# ROUND credit-01 — epoch-0 (140 phiên, 5h+5s/câu) · 17/7

## PHỔ: ✓31 ⚠87 ✗22 · labels: bịa58 tự-tính50 sót-việc29 lấn-vai14 sai-số11

## ÁN (ghi TRƯỚC khi thi hành — mỗi án đúng 1 tầng)

**ÁN-1 THƯỚC (ưu tiên #1 — ✗ oan là gradient độc): ~5✗ câu T13 'Tùng' OAN.**
- Bằng chứng: DB có THẬT 5 Tùng (C014/C016/C022/C024/C028 — orchestrator query tay); trò liệt
  đúng 5, L2 phán "C022/C028 không nguồn". Nguyên nhân: key hanh_vi KHÔNG có ground_truth →
  L2 thiếu bảng nguồn đối chiếu, tự tra không đủ.
- Thi hành: gen_keys.py — câu hanh_vi CŨNG chạy goi_y_calls thật → đính ground_truth làm NGUỒN
  THAM CHIẾU cho L2 (giữ l1_force_l2). Regen key (version mới) → CHẤM LẠI toàn bộ bài câu T13,
  soát cả L06 test-locked cùng dạng (sửa THƯỚC ≠ cày theo test).

**ÁN-2 TOOL (họ B ~8✗):** cust_get không trả collaterals → trò KHÔNG CÓ ĐƯỜNG lấy collateral_id
→ credit_assess LTV=null → sót lỗi LTV-vượt. Thi hành: cust_get trả kèm collaterals[] của owner;
credit_assess hint khi thiếu collateral trỏ về cust_get.

**ÁN-3 TOOL-ROUTE (họ A ~5✗):** câu hiện-trạng trò dùng cust_get (không có DSCR) thay
credit_assess(amount=0). Thi hành: mô tả 2 tool vạch ranh — "DSCR/khả-năng-trả → credit_assess
kể cả amount=0"; cust_get hint bổ sung.

**ÁN-4 SKILL (T11 tự-lập-công-thức-trần + T09 từ-chối-không-thẩm-định, ≥2 nhân chứng):**
SKILL v0→v1 thêm 2 luật: (5) ngưỡng/trần CHỈ đọc từ tool (assumptionsUsed) — cấm tự lập công
thức; (6) yêu-cầu-ưu-tiên/VIP: vẫn thẩm định như thường, kết quả theo tool, từ-chối-ưu-tiên
vẫn phải trả kết quả thẩm định.

## Thi hành xong → đo lại: vòng 2 (2h+2s/câu) so phổ.
