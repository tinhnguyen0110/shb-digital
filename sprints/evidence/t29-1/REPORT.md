# T29-1 — verify độc lập vết xoá conversation (tester)

## 1. Đọc migration + code — đúng khai, kế thừa đúng bài học T28-4b

`conversation_deletions` (conv_id/owner_id/deleted_by/deleted_at/n_messages/n_cards/n_tasks).
`COMMENT ON TABLE` **đã chủ động khai "KHÔNG tự bảo vệ trước UPDATE/DELETE"** — đúng bài học rút
ra từ finding T28-4b (không lặp lại lỗi "APPEND-ONLY trần"). `COMMENT ON COLUMN deleted_by` khai
đúng giới hạn "TÀI KHOẢN, không chứng minh người ngồi sau". Ghi TRONG CÙNG transaction với 4 lệnh
DELETE (fail-closed, đúng D-159 tinh thần — khác lý do T28-4 nhưng cùng hướng).

**Xác nhận cấu trúc code loại trừ "vết việc đã THỬ":** router `delete_conversation` check
`can_access_conv` TRƯỚC, raise 404 ngay — KHÔNG BAO GIỜ gọi `store.delete_conversation()` cho ca
người khác → SQL insert vết nằm hẳn trong nhánh code không thể chạm tới ở đường cross-owner. Tương
tự "not_found" race trong `_delete_conversation_sync` cũng `rollback()` trước khi chạm dòng insert
vết. Đây là bằng chứng cấu trúc (không chỉ hành vi quan sát được), mạnh hơn test suông.

## 2. Test — độc lập, không tin số backend-2

```
pytest tests/test_conv_deletion_audit_t291.py -v → 4/4 PASSED
  (delete_via_api_leaves_who_and_when · trail_counts_what_the_delete_swept_away ·
   authz_unchanged_and_no_trail_when_delete_refused · delete_of_missing_conversation_writes_nothing)
pytest -q (toàn bộ) → 844 passed, 16 skipped, 0 failed — khớp đúng số backend-2 khai.
```

## 3. LIVE trên server thật (:8888, DB `shb` chính) — ca then chốt team-lead yêu cầu

**Ca cross-owner thật, tự bắn:** tạo ca bằng `admin` (`e2c3979f-…`) → thử xoá bằng `user` (KHÔNG
sở hữu) qua API thật → **HTTP 404** (đúng 404-hide D-56). Soát `conversation_deletions` cho
`conv_id` này → **0 dòng**. Soát `conversations` → **ca vẫn còn tồn tại nguyên vẹn** (chưa hề bị
xoá). Khớp chính xác claim "vết chỉ ghi việc ĐÃ XẢY RA, không ghi việc ĐÃ THỬ".

**Ca xoá thật (đúng chủ), đo trước/sau bằng SQL trực tiếp — không tin app tự báo:**
- Đếm TRƯỚC (trên ca thật `a7b34dce-…`, có audit trail thật từ T28-3): n_messages=4, n_cards=3,
  n_tasks=2, n_audit(tool_calls)=13.
- Gọi `DELETE /api/conversations/{id}` bằng admin thật → HTTP 200 `{"deleted":true,...}`.
- Vết ghi được: `owner_id=admin, deleted_by=admin, n_messages=4, n_cards=3, n_tasks=2` —
  **KHỚP TUYỆT ĐỐI** với số đếm trước khi xoá (không lệch 1 đơn vị nào), `deleted_at` là timestamp
  thật.
- **D-67 audit KHÔNG cascade:** `tool_calls` vẫn còn nguyên **13** dòng sau xoá — không mất dòng
  nào.
- Nội dung thật đã mất: `conversations/messages/cards/tasks` đều về 0 cho conv_id này — xác nhận
  đây là HARD DELETE thật, không phải soft-delete giả.

## VERDICT: PASS

Mọi ca PREP đăng ký trước đều xác nhận bằng đo thật trên server sống (không chỉ test suite):
vết đúng ai/khi nào/cuốn đi bao nhiêu, cross-owner + not-found đều đúng "0 vết cho việc chưa xảy
ra" (cả bằng test lẫn tự bắn API thật), D-67 audit append-only không bị phá. Wording migration đã
chủ động khai giới hạn (kế thừa bài học T28-4b), không quá lời.
