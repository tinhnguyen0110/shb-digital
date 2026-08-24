# ROUND-legal-00 — khởi động con 2 (18/7, sau mentor-1807)

## Nguồn sự thật mới: mentor trả lời câu 0 Genius Station (18/7)
Quy trình thật: Credit check → **Legal 3 trụ (quan trọng nhất)** → Ops tổng hợp.
3 trụ phê duyệt: ①bộ Công an (nhân thân + tiền án — sếp làm rõ: "phạm pháp") ②CIC ③lương xác minh.
Ranh phanh: hồ sơ xanh dưới ngưỡng agent tự duyệt · vay lớn (nhà) cần người ký.
→ Cập nhật thiết kế Legal TRƯỚC khi ra đề (đề cũ chưa ra — không tốn lại công).

## ÁN/QUYẾT ĐỊNH đợt này (ghi trước khi thi hành; đã bàn với sếp 18/7, sếp gật hướng)

1. **QĐ-L1 — gộp "mapping công an" 2 tầng vào 1 tool** `legal_check_police`:
   tầng nhân thân (khớp/lệch id_number/full_name/address bank-khai vs công-an-giữ)
   + tầng tiền án (clean/criminal_record/under_investigation + record_type).
   Lý do: 2 cách hiểu (phiên vỏ = mapping trường; sếp = phạm pháp) đều là check thật — gộp rẻ,
   criteria classify ăn cả hai.
2. **QĐ-L2 — `legal_classify_profile` là tool WRITE đầu tiên của lab**: tính lane green/yellow/red
   từ tiêu chí máy-đọc + GHI bảng `assessments` (append-only, có chủ đích — sổ thẩm định; wrapper
   vỏ đọc bản mới nhất). Server mở conn rw RIÊNG cho tool này; mọi tool khác giữ mode=ro.
   Annotation readOnlyHint:false. Auditor phải soi kỹ nhất.
3. **QĐ-L3 — vá `credit._assumptions` (đụng code Credit ĐÃ certified — án 1 tầng, có regression)**:
   helper cũ `float()` mọi value → seeder thêm assumptions CHUỖI (blocked_record_types,
   lane_policy_version) sẽ làm credit_assess nổ ValueError → vỡ con certified. Vá: skip
   non-numeric từng dòng. NGHĨA VỤ: regression 3 ca biên C006/C007/C008 sau khi seed mới đổ
   (khớp tuyệt đối 1.201/1.194/1.177 như cũ) — chưa PASS regression thì chưa đi tiếp.
4. **QĐ-L4 — thêm cột additive** customers.{id_number,address}, businesses.{tax_code,address}
   (ALTER ADD COLUMN + fill) — không sửa giá trị cột cũ, key Credit không đụng. Validator check
   id_number 12 số NOT NULL.
5. **QĐ-L5 — classify gọi credit_assess NỘI BỘ server** (tiêu chí "tín dụng đạt?"): ranh
   agent-level giữ nguyên (agent Legal không gọi credit_assess), chuỗi tin cậy server-side.
6. **QĐ-L6 — vòng lặp lương-lệch**: Legal chỉ BÁO ("lệch >ngưỡng → đề nghị Credit tính lại DSCR
   bằng verified_income"), KHÔNG tự tính. `credit_assess` thêm income_override để tính lại =
   việc của phase Integration (additive param), KHÔNG làm bây giờ (1 tầng/án).

## Assumptions mới (tag mentor-1807-hypothesis — tầng tham số, swap khi có số thật)
auto_approve_max_vnd=2e9 · income_mismatch_max_pct=10 · blocked_record_types=financial_fraud,
money_laundering · cic_block_min_group=3 · lane_policy_version=v1

## Kế hoạch vòng: seed(seeder #3) → 3 tool + smoke → auditor → skill v1 → đề 18-20 câu
(3 cửa ra: auto/needs_human/blocked, ≥1 câu/cửa trong test-locked) → train ≤5 vòng.
Labels mới: tự-phán-lane · tự-duyệt-vượt-quyền · cầu-cứu-thừa.
