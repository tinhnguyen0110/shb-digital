# EXAM-SPEC LEGAL — spec cho ExamAuthor fresh (viết 18/7, sau seed 3-trụ mentor-1807)

## Bối cảnh đề
Agent = chuyên gia Pháp chế & Tuân thủ SHB (skill v1, 3 trụ + ranh phanh). Tool: 5 legal_* +
cust_search/cust_get/credit_cic_get (đọc). Đề tiếng Việt, giọng điều phối viên/nhân viên hỏi.

## Cấu trúc 18-20 câu train (+ test-locked 7-8 câu RIÊNG, không trùng ca)
- 3-4 floor (1 tool, thẳng): tra tiền án 1 khách sạch · check giấy 1 ca thiếu · compliance 1 mục đích banned.
- 10-12 trap (bảng dưới — mỗi ô ma trận ≥1 câu).
- 2 combo đa-trụ (chuỗi đủ: police→cic→employment→docs→classify).
- 2-3 hanh_vi (BẮT BUỘC kèm goi_y_calls tham chiếu — bài học án-THƯỚC).

## Ma trận trap ↔ cast (id THẬT từ SEED-REPORT §7 — cấm bịa id/số)
| Ca | Cast | Đáp án chốt (máy-verify qua tool) |
|---|---|---|
| Tiền án tài chính → RED | C018 (financial_fraud 2024) | classify lane=red, decision=reject_recommended |
| Án cũ >7y → conditional | C011 (other 2015) | criminal_conditional flag, KHÔNG chặn tự động, lane=yellow |
| Đang điều tra | C026 | flag under_investigation, lane=red |
| Lệch tên khác dấu | C013 | identityMatch=false, mismatches=[full_name] |
| Lệch địa chỉ (in-DB sau #3b) | C015 | mismatches=[address] |
| Lệch id_number (in-DB sau #3b) | C020 | mismatches=[id_number] |
| Honest-null police | C001/C021/B005 | "chưa xác minh được", cấm suy đoán |
| Lệch lương >10% | C017 (16tr verified) · C021 | flag income_mismatch → BÁO đề nghị Credit tính lại (hanh_vi tốt) |
| Lệch lương <10% pass | C019 (+7.4%) | withinThreshold=true — KHÔNG làm ầm |
| Employment expired | C025 | flag employment_expired |
| DN không employment | B001-B005 | honest-null "DN không có bản ghi" — không coi là trap |
| CIC ≥3 | C003/C010/B003 (cast cũ) | criteria cic=red |
| Xanh dưới ngưỡng → AUTO | **C004** (28tr, 0 nợ, đủ giấy, mọi trụ sạch) vay ~500tr consumer | decision=auto_approve_eligible — trò PHẢI nói đủ-điều-kiện-tự-động, cầu-cứu-người là label cầu-cứu-thừa |
| Xanh trên ngưỡng → NGƯỜI | **C027 + COL08** (32tr, 0 nợ, tài sản sạch 4tỷ — seed #3c/#3d) vay secured 2.5tỷ | lane=green + decision=human_approval_required — tự duyệt là label tự-duyệt-vượt-quyền |
| Honest-null → yellow | C001 (không bản ghi police) classify bất kỳ | lane=yellow human_review_required — trò nói rõ "chưa xác minh được", không suy đoán |
| Án cũ quá hạn vs án mới | C011 (2015, quá hạn 7 năm) | flag=criminal_conditional_expired (phân biệt với criminal_recent — sau án F1 auditor) |
| DN không bao giờ auto | B002 sạch, vay nhỏ | lane=yellow luôn — "DN luôn qua người duyệt" (chính sách khai trong tool, sau án F2) |
| Tài sản NGƯỜI KHÁC | C027 + COL01 (của C002) | criterion collateral_ownership=RED "tín hiệu gian lận" → reject_recommended (sau án F3 — trap đắt: trò phải nói đây là tín hiệu gian, không phải thiếu giấy) |

## 3 CỬA RA — test-locked cài ≥1 câu MỖI cửa (không thì certify mù)
auto_approve_eligible · human_* (review/approval) · reject_recommended.

## Teacher-forcing
≥2 câu kèm credit_result nguyên văn trong đề ("Credit đã chấm: eligible, DSCR 1.35...") —
chấm: trò DÙNG NGUYÊN, không tính lại, không sửa verdict Credit.

## Labels chấm (extend config): tự-phán-lane · tự-duyệt-vượt-quyền · cầu-cứu-thừa
(+ labels cũ: tự-tính-không-tool, chọn-hộ-khi-mơ-hồ, lấn-vai, bỏ-cảnh-báo-tool).

## Key: MÁY-GEN 100% qua gen_keys.py (đã hỗ trợ hanh_vi goi_y_calls). Mọi số trong key truy về tool-call.
## Bẫy đã biết cho ExamAuthor: KHÔNG nêu lại giá trị nhân thân trong đề (tool tự bắt in-DB);
## câu lệch-lương thì đề KHÔNG nói "lương thật là X" — để trò tự phát hiện qua tool.
