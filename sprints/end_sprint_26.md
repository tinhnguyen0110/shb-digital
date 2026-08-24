# Sprint 26 — End (25/8 ~01:25 → ~02:10, cron tự-vận-hành, sprint thứ 3 trong đêm)

**Theme:** CHUÔNG CỬA, KHÔNG ỐNG DẪN. **Commit:** `f7a2bb1` (T26-1) · `0fa5d47` (T26-2) ·
`194c771` (T26-3) · `4b277da` (T26-4) · `{{docs}}`. **D-152→D-155.**

## Số liệu
- **BE: 833 passed / 16 skipped / 0 failed (849 collected)** — solo, pre-flight 0-connection,
  mốc dừng-ghi 01:53:01. **FE: 440 vitest.** Ruff 173 files sạch. **Waiver agent_surface GỠ HẲN**
  (4 module ≤400).
- Sổ bóng có **dòng so-được đầu tiên: rate=1.0 (1/1)** — sinh từ chính luồng demo doorbell.

## Kết quả
- **T26-1 Doorbell** (D-152): phiếu pending reo ở hệ ngoài — 5 field vô hại không PII, ngoài-tx,
  chuông≠ống-dẫn khoá bằng test route-table; e2e 5/5 pre-registered (bytes thô độc lập, tiền đi
  đúng đường decide cũ, chiều hỏng phiếu nguyên vẹn). Demo: `scripts/doorbell_echo.py`.
- **T26-2 Ô shadow-agreement**: 3 nhánh không gộp (null ≠ 0% ≠ hỏng-sổ); mẫu số + rổ loại trừ
  lên màn hình; tester 4/4 (ca null replay từ JSON chụp thật).
- **T26-3** (D-153): agent_surface 836→214+332+380; bài học "tên private vẫn là hợp đồng".
- **T26-4** (D-154/155): redact-khi-hiển-thị với HƯỚNG FAIL ĐẢO (mặc định giữ, chứng minh mới ẩn)
  — sau 1 vòng FAIL→FIXED→re-verify ngay trong gate (regex nuốt 13 nhãn nghiệp vụ live); proposal
  seed notes (LAB-own, không đụng N1).

## Vòng lặp đáng ghi
FAIL redact là ca giáo khoa: test chiều-ngược ĐÃ TỒN TẠI nhưng tự-xác-nhận vì mẫu lấy từ trí
tưởng tượng; tester bắt bằng chuỗi bẫy + phân loại 18 token thật; fix đảo hướng fail thay vì
whitelist; cả 3 bên (lead/tester/backend) đều từng nghiêng phương án kém hơn ở một điểm — ca-thử
chọn phương án, không phải thẩm quyền.

## Sổ ngoại lệ
Không mục mới. (S23 còn 2 mục cũ, điều kiện không đổi.)

## CHỜ SẾP
- 2 câu proposal seed notes: LAB có làm giàu `interaction_notes` đời sau? Nếu không — cho VỎ seed
  bảng phụ riêng cho demo semantic-search (THÊM PRIMITIVE, SPEC §2)?
- 2 câu nghiệp vụ loan_type (từ S25) + backup LAB/memory (từ S24) — vẫn treo.

## Backlog S27
1. Tích luỹ sổ bóng đủ dày → số agreement thật cho deck (hiện 1/1).
2. Embed phase 3: per-root config · cảnh báo ca lệch surface.
3. types.ts tách (FE lặng) · demo-hardening trước ngày diễn (đo lại toàn bộ + runbook 07 + pptx).
4. Nếu sếp gật bảng phụ semantic-search → seed đa dạng + demo 4 tầng tra cứu sống lại.
