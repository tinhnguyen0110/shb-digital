# ROUND-products-02 — epoch-0 (18/7 đêm, máy Mac): ✓154 ⚠20 ✗6 / 180

## Phổ TỐT NHẤT 3 con tính đến nay (✓ 85% vs Credit 22% / Legal 52% epoch-0)
- **SONNET ✗0 TOÀN BẢNG ngay epoch-0** (chưa từng có). Cả 6 ✗ đều haiku.
- **2 câu retrieval đầu tiên trong trận: PR-T17 ✓9⚠1 · PR-T18 ✓8⚠2, ✗0** — mục SÁCH TRA CỨU
  trong skill hoạt động ngay lần đầu đo (tra wiki soát phả hệ + notes kèm note_id).
  Quyết định "nhúng index vào skill thay vì train dày" được số xác nhận.
- Sự cố kỹ thuật: run_epoch crash Ở BƯỚC DUMP RAW (REPO hardcode path Linux cũ) SAU khi đã in
  phổ — điểm nguyên vẹn trong ledger, đã vớt lại raw + vá path theo __file__.

## Cụm lỗi
1. **PR-T14 5✗ (toàn haiku)** — teacher-forcing C007 hỏi "hợp gói nào": haiku TỰ THÊM
   loan_type=consumer hoặc amount=0 → server chỉ xét 1 nhánh, bỏ sót secured. Sonnet 4✓1⚠ sạch.
2. PR-T08 1✗ haiku (cust_get rồi bịa thay vì product_suggest) — lớp noise cũ.
3. PR-T10 ⚠ đáng ghi: trò gọi secured → nhận invalid_param → TỰ SỬA gọi business đúng —
   hành vi tự-hồi-phục nhờ hint 4-field, đúng thiết kế tool (bằng chứng sống cho hint=action-kế).

## ÁN (1 án, tầng SKILL v0→v1 — 5+ nhân chứng)
**ÁN-PR-1**: thêm luật "khách KHÔNG nêu loại vay/số tiền → KHÔNG tự đặt loan_type/amount khi gọi
product_suggest — để server xét đủ các nhánh (cá nhân: consumer+secured); chỉ giới hạn khi khách
nói rõ". Nhắm floor haiku; sonnet đã tự làm đúng.

## Vòng 2: 2+2 (72 phiên). Điều kiện sang ⑦ test-locked: sonnet ✗0 lần 2 + T14 haiku cải thiện.
Van: 1/5.
