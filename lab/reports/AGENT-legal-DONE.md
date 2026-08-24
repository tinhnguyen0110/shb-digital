# AGENT LEGAL — CERTIFIED ✅ (18/7/2026, con 2/6)

## Phổ TEST-LOCKED (8 câu chưa từng thấy, mở 1 lần duy nhất, 2+2/câu)
- **SONNET (target): ✓10 ⚠6 ✗0 → CERTIFIED** (chuẩn: ✗0)
- HAIKU (floor-report trung thực): ✓8 ⚠6 ✗2 — 2✗ là lớp noise không-gọi-tool/hỏi-ngược (~5%,
  cùng lớp Credit ~4%; floor không chặn certify).
- 3 cửa ra đều sonnet ✓ trọn: auto (L01) · human_approval green-trên-ngưỡng (L04) ·
  reject (L03) · **ca gian-lận tài-sản-người-khác L08 (cast ĐỔI owner so train): S✓✓** — generalize được.

## Số vòng & chi phí
4 lần chạy: epoch-0 (5+5, 210 phiên) → r2 (2+2) → r3 (2+2) → test-locked (2+2, 32 phiên).
Tổng ~755 phiên (kể giáo viên + opus thanh tra) ≈ $35. Nhanh hơn Credit 2 vòng (đúng dự đoán
LEARNING con-1: mô-tả-cặp-tool + auditor + gen_keys-đã-vá từ đầu).

## Tiến hoá phổ train: ep0 ✓52%/✗14 → r2 ✗2 → r3 sonnet ✗0 lần 3 liên tiếp.

## Án chính (đủ vết trong ROUND-legal-00..04)
1. **ÁN THƯỚC lần 2** (~80 ⚠ oan): key đòi classify ở câu 1-khía-cạnh — trò đúng nghề (classify
   GHI SỔ, không được giao chốt thì không ghi). Sửa key 7 câu, không đụng test-locked.
2. **ÁN SKILL chống-lách**: sonnet tư vấn "ký uỷ quyền/tặng-cho rồi thế chấp" để lách tài-sản-
   người-khác → luật 10 CẤM tư vấn cấu trúc lách. Sau án: 0 phiên lách, L08 locked ✓✓.
3. **ÁN SKILL biên-bản**: nhận diện gian đúng nhưng không classify lấy phán quyết ghi sổ →
   "không biên bản = chưa xong việc".
4. 4 án auditor pre-train (expiry-án-chết, DN-khai-rõ, owner-mismatch-red, purpose-rỗng) —
   auditor bắt trước khi trò kịp dính.

## VERSION 4 DẤU (lúc certify)
skill **v3** · tool code **a354fd** · seed canonical **md5 e0a009e2** (file-sha đổi theo sổ
runtime assessments — đúng thiết kế) · answer-keys **8a4d43**.

## PHONG BÌ BÀN GIAO (lab → prod, phiên vỏ tự kéo về roles/legal/)
- `missions/shb-132/skills/legal/SKILL.md` (v3) — thay bản v0 prod đang cầm.
- `missions/shb-132/tools/functions/legal.py` — 5 tool: check_docs / check_compliance /
  check_police / verify_employment / **classify_profile (WRITE — ghi assessments; prod cần bảng
  assessments + quyền ghi qua PGConnAdapter; wrapper disburse đọc bản ghi mới nhất)**.
- Seed tham chiếu: bảng police_records / employment_records / assessments + 6 dòng assumptions
  (tag mentor-1807-hypothesis — auto_approve_max_vnd=2e9, income_mismatch_max_pct=10,
  blocked_record_types, cic_block_min_group=3, criminal_record_expiry_years=7, lane_policy v1).
- Labels chấm kèm (nếu prod muốn tự đo): tự-phán-lane · tự-duyệt-vượt-quyền · cầu-cứu-thừa.

## NEXT: Products (con 3/6) — kéo product_suggest từ prod về làm điểm start (đảo chiều mapping),
auditor bắt buộc, khuôn 8 bước như cũ. Đọc LEARNING trước khi vào.
