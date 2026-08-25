# Sprint 28 — End (25/8 ~06:40 → ~08:25, cron + lệnh sếp trực tiếp; sprint thứ 5 của đêm)

**Theme:** QUÉT 3 TRỤC (UI/UX · audit-coverage · perf) → FIX THEO FINDINGS + LỆNH SẾP GIỮA SPRINT.
**Commit:** `69d9f67` (build-fix) · `247b5f6` (T28-4, D-159) · `ea3d2df` (T28-5, D-160) ·
`bd10dfd` (T28-10) · `9bdf095` (T28-7+8, D-161/162) · `af72ed9` (T28-6+11, D-163) ·
`c388cf8` (T28-9, D-164) · `{{docs}}`. **D-159→D-164.**

## Số liệu (team-lead TỰ CHẠY LẠI độc lập lúc ~08:20, không lấy số của implementer)
- **BE: 840 passed / 16 skipped / 0 failed** (88.9s, TEST_DATABASE_URL) — baseline S27: 835. Ruff sạch.
  - Lưu ý tái-đo: chạy KHÔNG có `TEST_DATABASE_URL` ra 763/93 — 77 test DB skip lặng; số chuẩn
    phải đo trong đúng cửa sổ D-141.
- **FE: 475/475 vitest, exit 0** — baseline S27: 445 (+30). Typecheck sạch. `npm run build` 340ms
  (đầu sprint còn VỠ — xem phase 1). `build:embed` OK.
- Preflight: **8/8 máy-kiểm + 7 MANUAL** (thêm FE-build + responsive-manual).
- Perf: conv-detail **p50 ~65ms → ~10ms** demo-scale (tester 3 lô độc lập, đều ngoài dải nhiễu
  ±50%; KHÔNG trích "6.4×" làm hằng số — nhiễu run-to-run lớn).

## Phase 1 — 3 cuộc quét song song (evidence: `sprints/evidence/t28-{1,2,3}/`)
- **T28-1 UI/UX (frontend):** 2×P1 (WORDING-PENDING lộ màn khách · bảng chi-phí/token lộ cho
  người đi vay) + 3×P2 + 2×P3 + 2 điểm ĐẠT (lỗi-giữa-lượt tử tế, chống double-send) + vùng mù
  responsive khai tường minh (viewport automation cố định 1272). Tower 8/8 tab sạch (bộ dò DOM).
- **T28-2 audit-coverage (tester):** LỖ P0 — `assumptions` 2 cột, đổi knob cổng tiền 0 vết
  (đường NGƯỜI-psql, cả đội dùng suốt 5 sprint). 2 lỗ phụ (xoá-conv, login) → backlog.
- **T28-3 perf (tester):** TOP-3 nghi phạm kèm code-suspect; phát hiện khẩn: **`npm run build`
  app chính VỠ từ S23** (CSS comment chứa `*/`) — lớp "thứ-không-lệnh-nào-chạy".

## Phase 2 — fix theo findings (team-lead chấm ưu tiên)
- **T28-4 (P0, D-159):** trigger PG `assumption_changes` — bắt MỌI đường ghi kể cả psql tay;
  FAIL-CLOSED cố ý (ngược sổ bóng/chuông cửa: đây là nút tiền-tự-chảy); lời hứa dừng ở "lúc nào/
  từ gì sang gì/qua đường nào", KHÔNG nói "ai" (db_user = danh tính PG chung). `app_source` NULL
  là BẰNG CHỨNG đổi-ngoài-luồng. T28-4b: gỡ nhãn "APPEND-ONLY" hứa quá cơ chế (chính tác giả xoá
  được vết không dấu vết) → **luật H1 lần 6: tính từ tuyệt đối cần một phép đo trước khi ship.**
- **T28-5 (P1, D-160):** conv-detail 4 connect tuần tự → 1 connection; SQL nguyên văn, serializer
  dùng lại; KHÔNG thêm pool (SPEC §2). Số đo kèm đối chứng nhiễu do chính implementer khai.
- **T28-6+T28-11 (P1 + LỆNH SẾP, D-163):** cam kết khách về endpoint riêng (hết placeholder sống
  5 sprint); `wording_status` so CHẶT 'approved' (fail-closed); sếp xem màn giữa sprint → khối 6
  câu che chat thành **dòng nhỏ dưới ô nhập + hộp** (pattern ChatGPT, dòng tĩnh không phụ thuộc
  API). Kèm vá bug backdrop widget làm mờ CẢ TRANG host (DOM closest() true mà hình học tràn —
  screenshot mới lộ).
- **T28-7+T28-8 (P1, D-161/162):** màn khách ẩn model/chi-phí/token/tool-rank/model-picker (cờ
  `showOpsTelemetry`, 5 bề mặt kể cả embed; admin/RM chứng dương trực tiếp còn nguyên); header
  "— anh/chị vẫn có thể nhắn thêm" CHỈ khi input mở thật (1 nguồn). Kèm: vá đỏ-giả suite
  (scrollIntoView), **P3-2 rút lại** (12s "trễ" = MAIN lượt-2 chạy thật — đề xuất cũ là độc).
- **T28-9+T28-9b (P2/P3, D-164):** theme host demo + nền Lobby3D bám token; pixel-diff automation
  MÙ (đối chứng dương cũng 0 — tab hidden đóng băng render) → thước mới `data-scene-bg`
  đọc-thẳng-không-rAF (bản đầu của thước tự mắc đúng bệnh nó chữa).
- **T28-10:** preflight thêm mục máy-kiểm FE-build (nhánh đỏ chứng minh chạy được) + mục MANUAL
  responsive; docstring bỏ "THUẦN ĐỌC" tuyệt đối, khai 2 ngoại lệ.

## Bài học sprint (đã thành luật/test/memory)
1. **D-159 luật tính-từ-tuyệt-đối** (H1 lần 6, đủ mẫu thành luật chung): "append-only/không
   thể/luôn luôn" nghe như mô tả thiết kế nên lọt lưới đo — chỗ nào có nó, cần một phép đo.
2. **Đo lường:** đại lượng dao động phải đo LIÊN TỤC (P3-2); đối-chứng-dương ra 0 = phép đo mù,
   chưa kết luận được gì (pixel Lobby3D); câu hỏi hình học phải đo hình học + screenshot là phép
   đo chính cho "trông thế nào" (backdrop); thước đo mới cũng phải được đo (nhãn rAF kẹt).
3. **Điều phối (memory team-lead):** dispatch CHUỖI task = tin chen giữa bị nuốt tới hết chuỗi —
   4 lần một buổi; teammate lượt dài chỉ đọc tin đầu lượt sau. Chen khi sếp đang xem sản phẩm là
   chắc chắn xảy ra → dispatch từng task một, và lead grep code sau mỗi DONE thay vì tin chữ.
4. Số suite phải đo trong đúng cửa sổ env (TEST_DATABASE_URL) — thiếu là 77 test skip lặng.

## Sổ ngoại lệ / UNVERIFIABLE
- Responsive breakpoint: KHÔNG đo được ở môi trường automation (viewport cố định 1272,
  resize no-op) — đã thành mục MANUAL trong preflight; kiểm tay trên máy đổi được cửa sổ.
  Điều kiện xét lại: có môi trường browser đổi viewport. (architect-role duyệt 25/8.)
- Lobby3D pixel-live: đóng bằng thước `data-scene-bg` + ảnh mắt thường; pixel-diff giữ nguyên
  kết luận "hạn chế hình học khung cảnh + phép đo", không phải bug.

## Backlog nảy sinh (chưa làm, chấm sau)
- Server-side trim metrics theo role (D-161 là lớp trình bày; DevTools vẫn thấy response đủ).
- 2 lỗ audit phụ: xoá-conv không ghi ai · login không vết (T28-2).
- Bảo vệ chính sổ `assumption_changes` (PG user riêng + thu quyền) = việc VẬN HÀNH, ngoài code.
- Ca rác 61→67, tăng đều theo lô verify — chờ demo-hardening dọn có đối chiếu bằng chứng.
- `/api/agent-surface` 131ms: GIỮ chậm-chủ-ý (tờ khai phải nói thật trạng thái lúc gọi; cache
  mtime = mở cửa tờ-khai-nói-dối). Quyết định đã ghi, không mở task.

## Trạng thái cuối
7 commit đã push `private` (`69d9f67`→`c388cf8` + docs). Server :8888 sống suốt sprint (migration
thuần cộng). Debris khai báo: 2 ca frontend (T28-1) + 1 lượt chat đo T28-8 vào `Ca nhúng` + ca
tester T28-8 — tất cả chờ lô demo-hardening.
