# Sprint 29 — End (25/8 ~08:30 → ~10:35; sprint thứ 6 của chuỗi, tự-kickoff từ backlog S28)

**Theme:** BỊT NỐT LỖ AUDIT + CẮT TẠI NGUỒN + MÁY-CHẶN-THAY-LỜI-DẶN (phình có kiểm soát theo
findings mới: 3 task gốc → 8 task, mỗi task thêm đều sinh từ giới hạn tự khai hoặc FAIL của tester).
**Commit:** `9f9406a` (T29-1, D-165) · `5375d29` (T29-2, D-166) · `4aa7a76` (T29-3, D-167) ·
`359e060` (T29-4, D-168) · `c5364a5` (T29-2b+3b+3c, D-169/170) · `ea8c8c5` (T29-4b+4c, D-171/172)
· `{{docs}}`. **D-165→D-172.**

## Số liệu (team-lead tự chạy lại độc lập ~10:33)
- **BE: 896 passed / 16 skipped / 0 failed** (97s, TEST_DATABASE_URL) — baseline S28: 840 (+56).
  Ruff sạch. · **FE: 475/475** (không đổi — sprint thuần backend). Typecheck sạch, build 347ms.
- 3 migration thuần cộng (`b7c3d9e142a8` · `c9e2a5f83b71` + comment-fix), server :8888 không
  gián đoạn lần nào cả sprint.

## Kết quả
- **T29-1 (D-165):** vết xoá conversation — cùng-TX fail-closed (vết là phần của hành động huỷ);
  `deleted_by` từ claims phiên: ĐƯỢC nói "ai" vì API có auth (khác db_user PG của D-159), giới hạn
  khai đủ (tài-khoản ≠ người). Đếm msg/card/task TRƯỚC khi xoá. Sổ chỉ ghi ĐÃ-XẢY-RA (404/cross-
  owner → 0 dòng — tester bắn thật).
- **T29-2 (D-166) + T29-2b (D-169):** `auth_events` login/logout/OTP/Google — BEST-EFFORT ngược
  D-159/D-165 cố ý (login là cửa vào; chặn vì sổ phụ hỏng là tự bắn chân). Tiêu chí phân biệt
  hướng-fail 3 sổ vết thành văn. 2 lỗ tự bắt: thiếu lớp-chắn-2 (login chết thật — test khuôn cũ
  bắt ngay) + user_id luôn-NULL mà test-shape xanh → **"có dòng vết ≠ dòng vết dùng được"**.
- **T29-3 (D-167) + T29-3b/3c (D-170):** chỉ số vận hành cắt TẠI NGUỒN cho khách — REST detail +
  SSE task-event + toolcall-phẳng (FAIL tester bắt: fixture pass-through thiếu đúng field nguy
  hiểm). Xoá-khoá không đặt-None (đo được bằng field-set); cắt ở TỪNG KẾT NỐI (bus fanout chung);
  ranh giới CHỦ ĐÍCH không đệ quy card/phieu (cost trong card = phí khoản vay, dữ liệu của khách).
  Bằng chứng mạnh nhất sprint: 2 SSE connection HTTP thật cùng frame — khách không khoá, admin đủ số.
- **T29-4 (D-168):** `wiki_search` mặc định CHỈ văn bản còn hiệu lực — máy lọc thay lời dặn (từ
  quét architect: claim deck từng nói quá). LAB-first + sync AST. 2 lỗi chỉ-data-thật-mới-lòi:
  lọc-sau-LIMIT (bản chết chiếm slot — mất recall im lặng) + mẫu-số-đếm-trên-trang-thô.
- **T29-4b (D-171):** khoá sync LAB↔roles phủ phần LỌT-VÀO-CONTEXT (SKILL.md + SCHEMAS) — tiêu
  chí allowlist mới "chuỗi có lọt vào context agent không?" thay "ai-sở-hữu" (architect tự nhận
  tiêu chí cũ sai từ cách phân loại). Trình tự quét→dọn→bật: 6 lệch → dọn 2 + allowlist 4 + waiver
  1; khoá chứng minh có răng bằng drift giả.
- **T29-4c (D-172):** `ops_my_applications` nối vào LAB (architect: bỏ-dở ≠ thiết-kế; prod-only là
  ngoại lệ vĩnh viễn) — waiver ĐÓNG BẰNG DỌN, `_SCHEMA_WAIVER` rỗng có ý. **Câu hỏi ngược ra nhánh
  đắt: bộ đề operations 0/22 ca chạm luồng khách** — certify bấy lâu không nói gì về luồng đó
  (7/7 ca khoá biết sẵn application_id — bỏ qua đúng tiền đề của tool).

## Bài học sprint
1. **Tiêu chí hướng-fail cho sổ vết** (thành văn qua 3 case): nút tiền = fail-closed · phần-của-
   hành-động-huỷ = fail-closed cùng-TX · cửa-vào = best-effort 2 lớp chắn.
2. **"Có dòng vết ≠ dòng vết dùng được"** — test đếm-dòng xanh suốt trong khi cột quan trọng nhất
   rỗng; chấm NỘI DUNG vết, và đo live mới lộ.
3. **Fixture phải mang đúng field nguy hiểm** (họ D-155) — pass-through test xanh trên mẫu thiếu
   cost là xanh giả; "đã soát" bằng sed-cắt-ngắn là tuyên bố cho đoạn chưa đọc (Rule#0).
4. **Ranh giới cắt dữ liệu:** chỉ cắt thứ VỎ tự bắn, không cắt nội dung agent bơm — cắt-theo-tên-
   khoá ở nội dung nghiệp vụ là cắt nhầm dữ liệu của khách.
5. **Điều phối:** tin-chéo giữa các lượt dài lặp ~5 lần — chuẩn mới của backend-2: mỗi báo cáo dán
   kèm 1 lệnh grep/test verify-5-giây (lời khai implementer không phải bằng chứng, áp cho chính mình).
   Lead cũng sót 1 route (T29-4b) — tự bắt nhờ checklist author≠checker trước gate.

## Sổ ngoại lệ / ẩn số (§6b — architect-role duyệt 25/8)
- **Certify operations không phủ luồng khách** (T29-4c bước 1): backlog-có-điều-kiện — CORE :8961
  dựng + ĐÚC CA MỚI luồng khách (đề cũ đã cháy, chỉ dùng làm đối chứng hồi quy, phải gọi đúng tên).
  Điều kiện xét lại: trước lần certify kế / trước Đà Nẵng nếu sếp muốn claim luồng khách.
- Ẩn số retrieval (quét architect S29): entity-graph cố định 2 bậc · notes_search full-scan không
  claim "quy mô thật" · trần nhóm 0.15/0.25 là mốc-2029 lab đơn giản hoá — CẤM nói "đúng luật hiện
  hành" trên deck.
- Google login: vết đã có (stub-flow đủ đại diện); Google network thật ngoài tầm lab — khai đúng mức.
- LAB repo: 2 file sửa (retrieval.py + server.py) CHƯA COMMIT ở repo đó (còn WIP người khác, đội
  này không commit hộ) — chủ LAB cần commit sớm.

## Trạng thái cuối + backlog
6 commit code + docs đã push private. **HẾT backlog tự-quyết** — theo §7: đội dừng tự-kickoff,
chờ sếp. Hàng CHỜ SẾP: ngày demo (→ demo-hardening + dọn 67+ ca rác) · đúc đề luồng khách + CORE ·
loan_type ×2 · seed-notes ×2 · backup LAB · prompt-catalog-GATED · caveat "5 skill certified" trên
deck (architect đang cầm).

## Bổ sung sau đóng sổ (tester nộp báo cáo gộp 4b+4c ~10:38 — PASS, 2 mục theo dõi)
- **Flaky pre-existing (theo dõi riêng, KHÔNG gộp waiver D-171/172):** full-suite lần-1 ra 3 FAILED
  (`auth_events` / `legal_datalayer` / `signup_intake` — ngoài scope lô chấm), cả 3 PASS khi chạy
  đơn lẻ không sửa gì; lần 2+3 sạch 896/16/0 (luật 3-run §6b). Nghi ô nhiễm state DB chung
  `shb_test` giữa các suite. Điều kiện xét lại: tái diễn ở sprint kế → mở task cô lập state
  (fixture dọn theo suite), không nới test.
- **Comment stale** `roles/operations/functions.py:~304` ("LAB chưa có, KHÔNG phải re-sync" — sai
  từ khi T29-4c nối tool): dọn câu chữ ở cửa sổ sửa roles kế tiếp (đụng roles = nghi thức LAB-first,
  không đáng mở riêng); không phải lỗi khoá vì không lọt-context.
