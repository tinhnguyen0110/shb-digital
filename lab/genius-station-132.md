# CÂU HỎI GENIUS STATION cho #132 — CHỈ hỏi cái NON-INFERABLE (riêng SHB, khác giữa các bank)
> Nguyên tắc (sếp chốt): nghiệp vụ ngân hàng CƠ BẢN mình tự hiểu (quy trình tín dụng, credit,
> tuân thủ, giải ngân) → KHÔNG hỏi. Chỉ hỏi con-số/chính-sách/quy-tắc RIÊNG SHB (mỗi bank một
> khác, không đoán được) + cái quyết CÁCH CHẤM. Form: chọn "Ngân hàng & Tài chính" + Business/Technical.
> Async 10-30' → bắn SỚM, ưu tiên cao. Câu trả lời "con số/chính sách" → đưa THẲNG vào seed data + loss.

## NHÓM A — CON SỐ / CHÍNH SÁCH RIÊNG SHB (non-inferable — để seed data ĐÚNG)
> Không hỏi "credit scoring là gì" (biết rồi). Hỏi "SHB dùng ngưỡng/con-số nào" (không biết được).

[Business] 1. Với ca duyệt vay demo, SHB có khung con số cụ thể nào để đội seed cho SÁT thực tế
   không: khoảng lãi suất hiện hành, hạn mức theo phân khúc khách, tỷ lệ cho vay/tài sản (LTV),
   điểm/ngưỡng phê duyệt? (chỉ cần khoảng để mock đúng, không cần số mật)

[Business] 2. Có sản phẩm / quy định NỘI BỘ đặc thù SHB nào mà agent cần biết để trả lời đúng
   "kiểu SHB" (khác ngân hàng chung chung)? — vd sản phẩm vay riêng, chính sách ưu đãi, quy tắc
   compliance nội bộ.

[Business] 3. Ranh giới "agent được PHÉP quyết" vs "phải chuyển người": ở SHB, hành động nào
   agent tự thực thi được, hành động nào bắt buộc có người duyệt? (để thiết kế đúng human-in-loop)

## NHÓM B — QUYẾT CÁCH CHẤM (đề mỏng, không ghi tiêu chí đặc thù → phải hỏi)

[Business] 4. Ca nghiệp vụ mẫu nào SHB muốn thấy multi-agent xử lý end-to-end? (2-3 ví dụ yêu
   cầu liên-phòng-ban Credit+Legal+Operations — để mình chọn đúng ca demo SHB quan tâm)

[Business] 5. "Các agent phối hợp ĐÚNG" được đánh giá bằng tiêu chí cụ thể nào? Có trọng số không?

[Business] 6. "Điều KHÔNG muốn thấy" ở đề này là gì? (anti-pattern SHB trừ điểm)

## NHÓM C — DATA / API (Technical — quyết mock hay có sandbox thật)

[Technical] 7. "Execute actions in SHB's operational systems" — có API/sandbox SHB thật để agent
   gọi không, hay đội mock hoàn toàn? Nếu có, endpoint/schema cấp khi nào?

[Technical] 8. SHB có cấp mẫu dữ liệu nào không (hồ sơ vay mẫu, danh mục quy định, catalog sản
   phẩm) — kể cả anonymized/ký NDA — hay đội tự seed 100%?

## THỨ TỰ BẮN (async → xếp hàng sớm)
1. Bắn TRƯỚC: câu 4 + 7 + 8 (quyết ca demo + có data/API không = quyết cả kiến trúc).
2. Bắn tiếp: câu 1 + 5 + 6 (con số seed + tiêu chí chấm).
3. Câu 2, 3 bắn khi đã chốt ca demo.
- Đọc SHEET công khai: xem đội khác hỏi SHB gì → tình báo loss thêm.
