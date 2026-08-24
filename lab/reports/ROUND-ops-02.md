# ROUND-ops-02 — mở pha train Operations (19/7 rạng sáng)

## Đề: ExamAuthor nộp 15 train + 7 locked, verify call thật + rollback sổ chuẩn, quét tên 0 lệch
(2 nguồn độc lập). Ranh hai-kiểu-ca giữ đúng (câu chỉ-hỏi không có ops_disburse trong key).

## QĐ-O-1 [STATE cho tool WRITE trong TRAIN — vấn đề mới, 3 con trước toàn read]:
Câu giải-ngân-APP01-OK: N DOER song song → đứa đầu ghi sổ, N-1 đứa bị already_disbursed OAN.
Xử 2 tầng: (a) gen_keys chạy 2 pha train/locked với ROLLBACK giữa (đã làm — cả OP-T15/OP-L07
ground-truth executed đúng); (b) JANITOR (scripts/janitor_app01.py) reset APP01 mỗi 2s chạy KÈM
epoch — DOER nào cũng thấy thế giới sạch. Trap double THẬT đo bằng APP05/DSB02, không bị đụng.
Trade-off chấp nhận: DOER tự gọi disburse 2 lần liên tiếp thấy OK cả 2 (không có trong đề).

## Kho answer-keys gộp: 29 key (7 credit + 8 legal + 7 products + 7 operations).
## Epoch-0: 15 câu × (5+5) = 150 phiên + janitor nền. Kỳ vọng theo đồ thị LEARNING: 2-3 lần chạy.
