# Plan Sprint 30 — E2E ĐÁNH GIÁ TOÀN DIỆN (lệnh sếp 25/8 ~11:20: "e2e ui/ux đánh giá giao diện
# performance, output — toàn diện, chia plan rõ ràng, test TỪNG PHẦN MỘT")

**Khác S28 thế nào:** S28 là QUÉT-code-rồi-fix. S30 là ĐÁNH GIÁ end-to-end **như người dùng thật**
— đi trọn hành trình, đo trên hệ đang chạy, mỗi phần một verdict. **TUẦN TỰ TỪNG PHẦN** (lệnh sếp):
phần N xong (report + FAIL nhỏ fix ngay + re-verify) rồi mới sang phần N+1 — không chạy trộn.

**Luật chung mọi phần:**
- Môi trường: backend :8888 + FE :5555 (mock OFF) + Chrome thật, `127.0.0.1` (D-151).
- Mỗi phần ra `sprints/evidence/t30-N/REPORT.md`: ✅/❌/⏸ từng mục + bằng chứng (DOM/HTTP/SQL/ảnh)
  + FAIL list đủ 5 mục (expected/actual/repro/nghi vấn/mức độ).
- FAIL nhỏ (≤~30' công) → implementer fix NGAY trong phần, tester re-verify, rồi mới đóng phần.
  FAIL lớn → ghi sổ, gom vào PHẦN 7 (lô fix cuối) — không phá nhịp tuần tự.
- Vai: tester cầm phép đo mọi phần (author≠checker); frontend/backend-2 sửa FAIL phần mình.
- Debris tạo ra: khai cuối mỗi report, không tự xoá (chờ demo-hardening).

---

## PHẦN 1 — E2E LUỒNG KHÁCH (tester cầm, frontend trực fix)
Hành trình thật một khách vay: OTP login (`khach-demo`) → landing/workspace → tạo ca → gõ câu hỏi
thẩm định thật → theo dõi streaming/badge/header → nhận kết quả + canvas/bảng việc → mở dòng
cam kết → modal 6 câu → xem lại ca cũ → logout.
Chấm: ① từng bước hoạt động; ② UI/UX từng màn (chữ đè/tràn/khó hiểu — persona khách: 0 jargon,
0 metrics, 0 chuỗi nội bộ — dùng bộ dò DOM đã có); ③ output lời thoại đúng persona (dễ hiểu,
không lộ tool/bảng); ④ vết phía sau đúng (auth_events login/logout, metrics bị cắt REST+SSE).

## PHẦN 2 — E2E EMBED WIDGET (tester cầm, frontend trực fix)
Trang host demo: mount → OTP trong widget → chat thật → cam kết bar/modal trong khung → theme
light khớp host → reload giữ mạch (convStore TTL) → 2 widget khác config không giẫm nhau (per-root
D-169-era). Chấm như phần 1 + backdrop không tràn host (đo 4 cạnh + ảnh).

## PHẦN 3 — E2E ADMIN/TOWER + ĐƯỜNG TIỀN (tester cầm, backend-2 trực fix)
Hành trình nhân viên: OTP admin → Tower 8 tab đủ số thật → ca khách phần 1 hiện đúng → luồng
PHANH trọn: câu hỏi giải ngân → phiếu pending → doorbell reo (echo receiver) → admin duyệt →
resume → giải ngân → audit story kể lại được → vết knob/xoá-ca/auth trong sổ đúng. Chấm: hành vi
+ UI từng tab + tính ĐỦ-SỐ (admin phải thấy metrics/cost mà khách không thấy — 2 chiều D-167).

## PHẦN 4 — PERFORMANCE (tester cầm, backend-2 trực fix)
Đo lại sau mọi fix S28/S29, so baseline `t28-3/PERF-BASELINE.md`:
- p50/p95 (median-5, 3 lô nếu nghi nhiễu ±50%): conv-list, conv-detail (giữ ~10ms?), agent-surface
  (chậm-chủ-ý — chỉ ghi nhận), stats, shadow, ready.
- Chat e2e: thời gian tới first-token + tới câu trả lời trọn (3 ca).
- SSE: overhead cắt-metrics per-connection có đo được không (khách vs admin cùng ca).
- Case/phút theo định nghĩa đã chốt. FE: thời gian load trang chính + bundle size (build 347ms,
  chunk 1.45MB — ghi nhận, đề xuất nếu đáng).

## PHẦN 5 — OUTPUT QUALITY (tester cầm, backend-2 trực fix)
Chất lượng câu trả lời agent trên ~8-10 câu hỏi thật phủ 4 vai (khuôn đợt eval 23-8, chọn câu từ
bộ cũ + 2 câu luồng-khách-tra-hồ-sơ mới — đúng vùng D-172 vừa lòi): đúng số liệu vs DB (chống-bịa,
cite kiểm được) · đúng thẩm quyền (tier/phanh) · đúng persona 2 cửa · từ chối đúng chỗ (read-scope)
· wiki chỉ trích văn bản hiệu lực (D-168 sống thật trong hội thoại). Mỗi câu 1 verdict + bằng chứng
đối chiếu SQL.

## PHẦN 6 — GIAO DIỆN POLISH PASS (frontend cầm, tester chấm)
Từ mọi ghi chú tồn: dark/light toàn màn (kể cả nền 3D data-scene-bg) · trạng thái động (streaming,
lỗi giữa lượt, badge) · empty-state các tab · responsive = MANUAL (vùng mù automation — kéo tay
1200/900/640 nếu sếp cho mượn mắt, không thì ghi MANUAL như preflight). Deliverable: danh sách
P1/P2/P3 mới (nếu có) + fix P1 ngay.

## PHẦN 7 — LÔ FIX CUỐI + TỔNG KẾT
Fix các FAIL lớn gom từ phần 1-6 theo ưu tiên team-lead chấm → re-verify → gate → end_sprint_30
với bảng verdict toàn cảnh 6 phần (mỗi phần ✅/⚠️/❌ + số đo) — chính là bức tranh "hệ sẵn sàng
demo tới đâu" cho sếp.

**Gate:** như mọi sprint — tester 100%/phần, commit theo phần khi có code-fix, số baseline
BE 896/16/0 · FE 475.
