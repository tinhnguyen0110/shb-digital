# Sprint 18 — Sổ đóng (24/8/2026)

**Verdict sprint: SHIPPED — GIÁ TRỊ HÀNH VI KHÔNG CHỨNG MINH ĐƯỢC TRONG SPRINT.**
Plan hứa: "T18-4 không đạt → sprint KHÔNG được đóng là thành công" — giữ lời. Đây KHÔNG phải
sổ đóng của một sprint thành công; nó là sổ đóng TRUNG THỰC của một sprint ship được code tốt
nhưng chưa chứng minh được giá trị hành vi của nó, và trên đường đo tìm ra một phát hiện
QUAN TRỌNG HƠN cái nó định đo. Đội này bán số thật, không bán chuyện (team-lead, 24/8).

## 1. Sprint làm gì

"Trí nhớ phòng ban = SỔ CHUNG": `_case_findings_block()` — vỏ tự bơm kết quả các phòng ĐÃ XONG
trong ca vào `system_prompt` của sub kế tiếp (khuôn `_runtime_context_block` D-86), thay cho
kênh trí-nhớ-duy-nhất-qua-MAIN (lossy `_summarize` 3000 ký tự + luật D-52 "chép nguyên văn"
là lời-dặn). Hướng C-đẩy — chọn sau khi loại B-session-resume có dẫn chứng (DevCrew) và hoãn
C-tra-tool (bắt agent nhớ gọi = lại lời-dặn).

## 2. Đã ship (2 commit, pass review + unit)

| Task | Commit | Nội dung |
|---|---|---|
| T18-1 | `628234f` | `_case_findings_block` — cắt 2 tầng 1500/8000, bỏ-cũ-trước + `[đã lược N]`, 0 ID rò (regex UUID), fail-open tuyệt đối. +7 test |
| T18-2 | `4e8b5c4` | Ghép vào `_build_sub_options`, `log_prompt_size` đo SAU ghép. Case ĐINH: conv trống → prompt `==` mount_role byte-for-byte. +3 test |

**Test: 523 → 533** (0 fail). Server live nhận code qua `--reload` — chi tiết này về sau thành
một delta phải đếm (xem §5).

## 3. Đo lường — TRỌN QUỸ ĐẠO, không chỉ số cuối (luật team-lead)

**T18-3 (ngân sách prompt): PASS.** Mắt xích cuối 17.9KB « 60KB; delta +8157B GIỐNG HỆT cả 4
vai (khối độc lập vai nhận); cận trên PHÂN TÍCH ~20KB cho MỌI conv (cap 8000 ký tự) — biên 3×.

**T18-4 (hành vi — Legal có DÙNG số của Credit không): KHÔNG CHỨNG MINH ĐƯỢC.**

| Vòng | Protocol | Kết quả |
|---|---|---|
| 5 mẫu tự nhiên | MAIN dispatch thật | 4/5 dẫn đúng DSCR — NHƯNG 5/5 brief MAIN đều CÓ SẴN số → tương quan, không phải nhân quả |
| Round cô lập 1 | brief TRỐNG danh tính | 0/3 — Legal từ chối ĐOÁN danh tính từ khối ngữ cảnh → **datum DƯƠNG: kỷ luật identity** (block là ngữ cảnh, brief là lệnh) |
| Round cô lập 2 | brief có tên+id+tiền, không DSCR | 2 VOID (chặn ở gate purpose mơ-hồ/ghép-đôi — lỗi soạn brief, censored theo luật valid-sample chốt thành văn TRƯỚC round 3) + **1/1 tới-điểm-đo → DÙNG ĐÚNG** |
| Round cô lập 3 (CUỐI) | brief mục đích đơn-rõ | **0/3 VALID** — cả 3 chặn ở gate MỚI (đòi mã purpose_code chính xác, không tự tra wiki) → theo luật chốt trước: confound mới = DỪNG, không vòng 4 |

**C016 — bằng chứng nhân quả ĐỘC LẬP (ngoài mọi phép đếm, chốt trước round 3):** Legal nhận
brief KHÔNG SỐ, tự dẫn **DSCR 2.312 khớp thập phân** với `credit_assess` gốc. Nguồn KÍN về mặt
cấu trúc: toolpack legal KHÔNG có `credit_assess` (không thể tự tính), output
`legal_classify_profile` KHÔNG chứa DSCR (trích audit thật) → số CHỈ CÓ THỂ đến từ
`<case_findings>`. **Khối HOẠT ĐỘNG ĐƯỢC khi model tới đúng điểm cần nó** — một lần, thật,
kiểm chứng được.

## 4. Ba tầng sự thật (thứ tự quan trọng giảm dần)

1. **Phát hiện THẬT của S18 — không nằm trong plan:** `purpose_code resolution` của Legal là
   NÚT THẮT NON-DETERMINISTIC. C016 tự `wiki_lookup` ×2 tra danh mục rồi tự quyết; 3 case round
   3 (mục đích đơn-rõ y hệt) đi thẳng sang hỏi người, 0 lần tra wiki. Cùng họ với CR-01-multi
   và đúng hành vi mà SKILL legal luật #3 "TRA HẾT TRƯỚC KHI HỎI" (eval 23/8) sinh ra để chống —
   tức luật #3 là LỜI DẶN và đang KHÔNG cắn ổn định. Nút thắt này che khuất mọi phép đo hành vi
   phía sau nó. → Nến sửa bằng CƠ CHẾ (bài N2), không phải thêm lời dặn — backlog §7.
2. **Bệnh-27% hiếm hơn giả định:** MAIN chép số vào brief 5/5 (100%) trong mẫu tự nhiên. Giá
   trị thật của khối KHÔNG phải "chữa bệnh MAIN quên chép" (bệnh đó 0/5 trong mẫu) mà là: lưới
   đỡ đuôi phân phối + thay `_summarize`-cắt-3000 + cầu cho role KHÔNG kề nhau trong chuỗi.
3. **Kỷ luật identity là datum dương:** Legal thà hỏi lại chứ không đoán danh tính khi brief
   không neo — với hệ ngân hàng đây là hành vi chống-bịa ĐÚNG, được ghi nhận thay vì bị đếm lỗi.

## 5. Quyết định đóng: khối GIỮ ON (D-103)

Lý do: (a) vô hại có bằng chứng — conv trống giữ prompt byte-for-byte, chi phí ≤ ~10KB/prompt,
0 regression trên 533 test, 0 sự cố qua toàn bộ chiến dịch đo; (b) C016 chứng minh nó hoạt động
tại điểm cần; (c) gỡ ra thì mất luôn lưới đỡ mà mẫu 5-tự-nhiên không đủ n để bác. Điều kiện xét
lại trong D-103. Bài học vận hành kèm: `--reload` làm code live TỪ CÚ SAVE — mọi phép đo sau
này phải đếm cả delta "đang trên đĩa" (đã vào memory architect).

## 6. Gate 3 (từng ô)

☑ end_sprint số liệu độc lập (523→533 architect tự chạy; quỹ đạo đo của tester có audit/conv id
đối chiếu được) ☑ architect đọc trọn function (2 vòng review riêng T18-1/T18-2) ☑ tester
validate (T18-3 PASS; T18-4 kết cục ghi trung thực theo luật chốt-trước) ☑ test 533 ≥ baseline
523 ☑ phát hiện ngoài scope ĐÃ ghi (purpose_code bottleneck §4.1; debris #216-218/#220 → cơ chế
reset Việc-4; grades stale → errata S17) ☑ commit format ☑ invariant §15 giữ (0 ID rò — test
regex UUID) ☑ UNVERIFIABLE: "khối có được dùng ở đuôi phân phối thật không" — KHÔNG kiểm được
trong S18, vào sổ ngoại lệ dưới.

**Sổ ngoại lệ (§6b):** `T18-4 hành vi — không chứng minh được, 2 confound liên tiếp khác nhau
chặn trước điểm đo — 24/8 — architect duyệt — điều kiện xét lại: sau khi purpose_code hết là
nút thắt (backlog §7), đo lại 1 round duy nhất theo đúng protocol round-3.`

## 7. Backlog đẻ ra từ S18 (sprint sau, KHÔNG làm bây giờ)

- **Purpose_code: cơ chế thay lời dặn** — hướng khả dĩ: tool nhận purpose text tự map (đụng LAB
  → LAB-first) · hoặc bơm danh mục purpose vào chỗ model bắt buộc đọc (tầng vỏ). Chưa chốt.
- **Cách trình bày khối**: câu "KHÔNG mặc nhiên tin" có thể đang kìm model dùng dữ kiện đã
  xác minh — cân nhắc tách "dữ kiện ĐÃ XÁC MINH bởi phòng X (dùng được)" vs "cần đối chiếu".
- Đo lại T18-4 (1 round, protocol round-3) sau khi 2 mục trên xong.
- CR-01 ×3 (cam kết waiver S17/D-99 — vẫn chạy, giờ có thêm khung đọc: cùng họ purpose-gate).

## 8. Debris + trạng thái

Debris chiến dịch đo T18-4: assessments #216 (C002) · #217 (C005 **RED — mìn sống**) · #218
(C009) · #220 (C016) — cơ chế dọn: `reset_bench_fixtures` Việc-4 (backend-2, đang chạy; quy tắc
`^C0\d+$` trừ pathology). Cố ý KHÔNG mổ tay (team-lead: lần chạy thật đầu của reset script trên
đám mìn này chính là bài test của cơ chế).
