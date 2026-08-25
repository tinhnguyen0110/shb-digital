# T29-4 — verify độc lập `wiki_search` lọc `status='active'` + khoá sync LAB (tester)

## 1. Test độc lập

```
pytest tests/test_wiki_search_active_t294.py -v → 9/9 PASSED (gồm 2 ca hồi quy đích danh +
  ca status IS NULL + ca wiki_lookup giữ nguyên + ca role-filter vẫn sống)
pytest tests/test_lab_sync_lock_legal_retrieval.py -v → 2/2 PASSED, KHÔNG bị skip (LAB sibling
  repo có mặt trên máy — xác nhận phép đo thật, không phải skip-giả)
pytest -q (toàn bộ, CÓ TEST_DATABASE_URL) → 870 passed, 16 skipped, 0 failed.
```

**Lệch số nhẹ so khai (867) — truy nguyên, không phải lỗi:** phát hiện file MỚI
`tests/test_sse_metrics_scope_t293b.py` (+3 test) đã nằm sẵn trên đĩa — đây là T29-3b (SSE
follow-up) team-lead đã báo trước "chưa cần đụng ở task này". 867+3=870, khớp khít. Không chấm nội
dung T29-3b, chỉ ghi nhận sự tồn tại để giải thích số liệu.

## 2. Ca then chốt #1 — 2 lỗi hồi quy tự bắt, verify LIVE trên dữ liệu THẬT (không chỉ test)

Gọi thẳng `wiki_search()` với `sqlite3.connect('deploy/seed/shb-132.db')` (DB thật, không phải
fixture test) + đối chiếu bằng SQL trần độc lập (không tin số hàm tự báo):

**q='lãi suất', limit=5 (lỗi #1 — lọc-sau-LIMIT mất recall):**
```
SQL trần (không LIMIT): 6 trang ACTIVE khớp
wiki_search(limit=5): 5 kết quả, TẤT CẢ status='active'
Trang thứ 5: goi-tieu-dung-linh-hoat  ← ĐÚNG CHÍNH XÁC trang team-lead nêu tên, với tới được
```
Xác nhận: không còn hiện tượng bản chết chiếm slot khiến trang sống thứ 5 rớt khỏi kết quả.

**q='tín dụng', limit=5 (lỗi #2 — mẫu số nói dối):**
```
SQL trần (đếm status<>'active' khớp, KHÔNG giới hạn): 5 trang
wiki_search: filtered_inactive=5  ← KHỚP TUYỆT ĐỐI, không phải đếm trên vài dòng thô đầu
```

## 3. Ca then chốt #2 — LAB↔roles chỉ còn 1 hunk lệch (D-68c), diff TOÀN FILE tự tay

```
diff shb-digital-experts/.../retrieval.py roles/_retrieval/functions.py
→ ĐÚNG 1 hunk (253c253,256): MIN(via) + 3 dòng comment DEVIATION tại chỗ, đúng nội dung D-68c.
```
Dùng `diff` trần cấp byte trên TOÀN FILE (không chỉ AST-per-function như test có sẵn) — bao quát
hơn, loại trừ khả năng có sai khác ở phần module-level/REGISTRY mà test AST-per-function không so.
Kết quả khớp đúng khai: đúng 1 hunk, đúng vị trí, đúng nội dung.

## 4. `status IS NULL` — xử đúng chiều fail-safe

Test `test_null_status_is_treated_as_not_in_force` (đã chạy ở mục 1): trang `status=NULL` →
KHÔNG lọt kết quả mặc định VÀ vẫn được đếm vào `filtered_inactive` (không rơi vào khe giữa 2 câu
SQL as documented trong code: `status IS NULL OR status<>'active'`). PASS.

## VERDICT: PASS

Cả 2 lỗi hồi quy tự bắt đều xác nhận sửa đúng bằng dữ liệu SẢN XUẤT THẬT (không chỉ test fixture),
đối chiếu SQL trần độc lập khớp tuyệt đối kể cả tên trang cụ thể. LAB↔roles xác nhận đúng 1 hunk
lệch bằng diff toàn file tự tay (không chỉ tin test AST có sẵn). `status IS NULL` xử đúng, không
rơi khe. Test suite 9/9 + 2/2 (không skip) + full 870/16/0 (lệch giải thích được, không phải lỗi).
