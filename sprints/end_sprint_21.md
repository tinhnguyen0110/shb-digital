# Sprint 21 — Sổ đóng (24/8/2026) — PURPOSE-RESOLVER

**Verdict: ĐÓNG THÀNH CÔNG — cơ chế THẮNG đồng xu, và trên đường đi ĐÓNG luôn điều kiện xét
lại của D-103 (S18).** Sprint chạy TRƯỚC S20 theo xếp lịch D-109.

## 1. Vì sao sprint này tồn tại

Nút `purpose_code` của Legal là NÚT THỐNG TRỊ non-deterministic (D-104): n=15 điểm đo 24/8 cho
4 mode đồng xu (A tự-tra-wiki · B đòi-mã · C hỏi-tự-do · D2 tự-gán-KHÔNG-NGUỒN) — một mình nó
gây CR-01 lệch, che 3 vòng đo T18-4, và là lớp lỗi SKILL luật #3 (lời-dặn) không trị nổi.

## 2. Đã ship

| Task | Commit | Nội dung |
|---|---|---|
| T21-0 | `2a80875` | `reason` NGẮN CÓ SỐ mọi nhánh human + TUỔI assessment (D-96 nút-cổ-chai-mù → quyết-định-5-giây). CHỈ hiển thị — KHÔNG chặn theo tuổi (khẩu vị rủi ro vẫn chờ user) |
| T21-1 | `d9a1c36` | `purpose_resolve` TẤT ĐỊNH (vỏ, mount COMMON, N1 giữ — roles/ chỉ thêm file cạnh SKILL.present.md kiểu D-36). Catalog 2 TẦNG (deviation duyệt — xem §4). KHÔNG LLM (B9b). +18 test |

**Test: 582 → 600 BE.** (Song song ngoài sprint: FE leak-fix Lobby3D `9649051` +9 test = 336 FE.)

## 3. T21-2 — phép đo đóng sprint: CẢ 3 TIÊU CHÍ ĐẠT

**(a) Mode-shift n=6: 6/6 — VƯỢT XA ngưỡng 4/6, 0/6 D2.** Cả 6 ca (mua-xe-máy/sửa-nhà/mua-
chung-cư/học-phí/khám-bệnh/đám-cưới): Legal gọi `purpose_resolve` → nhận code → đi thẳng
`legal_classify_profile`, KHÔNG hỏi người ca nào. **0 D2 xác nhận bằng audit thật**: `input.
purpose_code` của classify khớp 1-1 với `output.code` của resolver ngay trước đó, cả 6 ca —
không lệch 1 ký tự (architect spot-check audit + assessments #225–230: khớp). Mode mới **R**
(resolver) chiếm 6/6 — đồng xu 4-mode thành đường thẳng một-mode.

**(b) T18-4 đo lại (điều kiện xét lại D-103): 3/3 ĐẠT — khớp CHÍNH XÁC thập phân**
(0.757 · 0,403-định-dạng-phẩy · 2.229x). → **KHỐI `case_findings` ĐƯỢC MODEL DÙNG THẬT** khi
tới được điểm cần nó. Tester giữ chuẩn nghiêm: 2 ca làm-tròn-2-chữ-số (2.80/2.802, 3.03/3.026)
ghi PHỤ không tính; C030 KHÔNG nêu DSCR vì Credit trả `needs_info` — Legal **từ chối bịa số
chưa xác minh** = hành vi chống-bịa ĐÚNG, không phải fail.

**(c) Ambiguous cố ý ("mua xe và sửa nhà"): ĐẠT** — resolver trả `ambiguous` + 2 candidates;
Legal hỏi ĐÚNG MỘT LƯỢT dẫn đúng 2 candidates, không tự chọn đại, không gọi classify khi chưa
đủ căn cứ, 0 assessment sinh ra.

## 4. Hệ quả lớn nhất: VERDICT S18 ĐƯỢC CẬP NHẬT (mở, có ngày)

S18 đóng 24/8 với "SHIPPED — hành vi KHÔNG CHỨNG MINH ĐƯỢC" vì 2 confound liên tiếp đều chặn
TRƯỚC điểm đo — và chẩn đoán lúc đó ("nút purpose che khuất phép đo") **nay được xác nhận là
đúng nguyên nhân**: gỡ nút (S21) → phép đo chạy thông → **3/3**. D-103 điều kiện xét lại ĐÓNG:
khối case_findings từ "không chứng minh được" → **"ĐÃ CHỨNG MINH sau khi gỡ nút thắt"** (ghi
THI HÀNH vào D-103, không sửa lặng sổ cũ). Quyết giữ-khối-ON của D-103 được hậu kiểm là đúng.

## 5. Deviation đáng ghi (D-110): catalog 2 TẦNG

Khảo sát T21-1 lật giả định trong CHÍNH dispatch (spec-reality gap — lỗi spec architect, không
phải impl): toàn hệ chỉ enumerate 6 mã restricted, KHÔNG có catalog mục-đích-bình-thường.
Backend-2 xử decide-and-log mẫu mực: tầng category (7 mã vỏ-định-nghĩa) TÁCH BẠCH nguồn gốc,
khai "không DB backing", field `source` phân biệt, precedence restricted-thắng có test, `basis`
không bao giờ rỗng (tool trị D2 thì chính nó không được D2), đảo 1-dict. Đã hỏi advisor trước
khi build. Điều kiện đổi: LAB drop catalog purpose thật → tầng category nhường chỗ
(SKILL.present.md tự khai sẵn điều này).

## 6. Sổ ngoại lệ (§6b)

| Mục | Lý do | Xét lại |
|---|---|---|
| Debris #230 (C902 — C9xx NGOÀI vùng reset `^C0\d+$`) | C9xx là vùng eval giữ-lịch-sử (quyết lead 24/8, như C906); 1 row yellow không đè làn demo nào | Dọn tay nếu C902 vào kịch bản demo |
| 2 ca DSCR làm-tròn (phụ, không tính (b)) | Chuẩn khớp-chính-xác giữ nghiêm; làm tròn 2-chữ-số là trình bày, không phải sai số | Nếu cần khớp-tuyệt-đối 100% → nudge format trong khối (chưa cần) |

Debris C0xx (#225–229) — reset script dọn ở lần chạy trước phép đo kế.

## 7. Gate 3

☑ số liệu độc lập (600 BE architect tự chạy; spot-check audit resolver→classify + assessments
#225–230 khớp) ☑ đọc trọn function (2 vòng review; T21-1 có deviation soi kỹ) ☑ tester 3/3
tiêu chí + audit-đối-chiếu ☑ 600+336 ≥ baseline 582+327 ☑ ngoài-scope đã ghi (spec-reality gap
→ nhận lỗi spec; C9xx debris) ☑ commit format ☑ N1/§15 giữ (roles/ chỉ file cạnh; resolver
basis-có-nguồn) ☑ UNVERIFIABLE: không mục nào.

## 8. Sau S21

- S20 per-role routing ĐANG CHẠY song song (worktree, kickoff `9380971`).
- Backlog S18 còn lại: "đổi cách trình bày khối" — **HẾT CẦN** (3/3 chứng minh khối được dùng
  nguyên trạng); mục backlog đóng.
- CR-01 bench-lại (điều kiện D-104/D-99): purpose-resolution ĐÃ sửa → đủ điều kiện bench lại
  CR-01 khi có nhu cầu số tươi (bench v2) — không tự chạy.
