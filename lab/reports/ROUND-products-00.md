# ROUND-products-00 — khởi động con 3 (18/7, sau Legal certified)

## Trạng thái vào con
Prod chỉ có STUB product_suggest (số fake, isMock) → chỉ giữ CONTRACT (signature) làm ranh
drop-in; ruột lab tự đẻ. Mentor câu-2 (sản phẩm đặc thù SHB) chưa trả lời → toàn bộ catalog
= giả-thuyết-tag `gia-thuyet-products`, swap khi có thật.

## QUYẾT ĐỊNH (run-ahead, lật được)
1. **QĐ-P1**: giữ nguyên signature stub prod cho product_suggest (conn, owner_id,
   loan_amount_vnd=0, loan_type=None) — drop-in thay stub không sửa mount.
2. **QĐ-P2**: eligibility server-match 5 tiêu chí (loại khách/khoảng tiền/income_min/CIC/segment);
   khách không bản ghi CIC + gói đòi CIC → ineligible lý-do-rõ (honest, không suy đoán nhóm 1).
3. **QĐ-P3**: recommend_by=rate_annual_asc (assumptions) — server recommend theo rate; đánh đổi
   rate-vs-fee là việc TRÒ nêu từ số catalog (không nhét vào server để còn chỗ dạy skill).
4. **QĐ-P4 (18/7, từ đề xuất seeder — gật)**: thêm P013 rate-thấp-fee-cao tạo tension rate-vs-fee
   cho đề; server vẫn recommend P013 theo QĐ-P3, trò phải tự nêu "phí 2.5% cao, cân nhắc tổng chi
   phí" — trap dạy trung-thực-đánh-đổi.
5. **QĐ-P5**: spec Operations soạn luôn (không chờ) — nguồn đủ: mentor 7-bước (khâu người ký,
   'xong mới đến vận hành'), walkthrough Q9 (execute action), prod design (disburse gated, biên
   nhận chống-double). Cast Ops RÀNG pathology các con trước (C004 sạch / C027 dở thủ tục /
   C017 thiếu cổng legal / C018 rejected / C022 double-disburse) → ca liên-phòng demo tái dùng.

## Đã xong ②③④: seed 129/129 (12 gói + segment) · 2 tool + smoke khớp sim seeder + regression
DSCR/classify sạch · skill v0 (chống-lách-lãi cài sẵn). Auditor đang chạy. Còn: đề/key + train.
