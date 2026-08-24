# T27-1 — verify độc lập (tester, author≠checker)

Claim FE (qua team-lead): tách `types.ts` (497 LOC) → 9 module domain + barrel `types/index.ts`.
3 bằng chứng máy khai: (1) 0 call-site sửa/82 file, (2) export set 61=61, (3) 440/440 + typecheck
sạch. Khẳng định thêm: barrel `export type *` chỉ re-export KIỂU, 0 giá trị runtime.

**KHÔNG nhận lời khai — verify lại từng mục bằng lệnh thật, dán output dưới.**

## 1. Export set 61=61 — TỰ ĐẾM, KHỚP

```
grep -oE '^export (type|interface) [A-Za-z0-9_]+' .archive/types.ts.pre-T27-1 | wc -l   → 61
grep -h cùng pattern trên 9 module (không tính index.ts)                                  → 61
diff 2 danh sách tên (sort) → RỖNG (61/61 tên khớp tuyệt đối, không chỉ khớp số lượng)
```
PASS.

## 2. "0 giá trị runtime" — TỰ CHỨNG, không chỉ tin khai

```
grep -nE '^(export )?(const|function|enum|class) ' .archive/types.ts.pre-T27-1   → RỖNG
grep -nE '^(export )?(const|function|enum|class) ' src/types/*.ts                → RỖNG
```
Xác nhận độc lập: cả bản gốc lẫn 9 module mới đều 0 khai báo giá trị runtime ở top-level —
`export type *` trong barrel an toàn vì không có gì để mất. PASS (mạnh hơn "khai đúng": tự
grep ra bằng chứng, không chỉ tin claim).

## 3. Cross-import giữa 9 module — đúng như khai (1 chỗ)

```
grep -n "^import" src/types/*.ts
→ src/types/sse.ts:4: import type { ConversationStatus, OrchTask } from './conversation';
grep -n "^import" .archive/types.ts.pre-T27-1 → RỖNG (bản gốc 1 file, không cần import)
```
Đúng 1 cross-import, đúng như FE khai ("1 import chéo do compiler tìm ra"). PASS.

## 4. "0 call-site sửa" — verify bằng GIT DIFF (bằng chứng mạnh nhất, không phải đếm file import)

```
git diff --stat HEAD
→  DECISIONS.md          |  18 ++
   frontend/src/types.ts | 497 --------------------------------------------------
   2 files changed, 18 insertions(+), 497 deletions(-)
```
**Chỉ 2 file tracked đổi: `types.ts` (xoá) và `DECISIONS.md`. KHÔNG file nào khác trong git diff.**
`src/types/` là thư mục mới (untracked). Đây là bằng chứng dứt khoát: build/test/typecheck xanh
mà 0 file gọi nào bị sửa dòng nào — mạnh hơn hẳn việc đếm số file import (vì git diff bắt MỌI
thay đổi dòng ở MỌI file tracked, không phụ thuộc regex của tao có bắt đúng cú pháp import hay
không).

**Lệch số liệu phát hiện (không phải FAIL, ghi minh bạch):** FE khai "82 file". Tao tự đếm bằng
regex các biến thể (`^import`, multi-line, non-comment from-clause) ra 75-76 file thực sự import
từ path `../types`/`./types`/`@/types` (47-48 non-test + 28-29 test), không ra đúng 82. Không lần
ra nguồn gốc chênh lệch (có thể FE đếm theo cách khác, vd tổng số lần match thay vì file, hoặc
gộp cả `.tsx`/`.mdx` nào đó tao bỏ sót). **Không ảnh hưởng verdict** vì bằng chứng quyết định là
git diff --stat (mục trên), không phải đếm file — số 82 chỉ là con số phụ trong lời khai, sai số
đếm không đồng nghĩa có call-site bị sửa (git diff đã loại trừ khả năng đó tuyệt đối). Ghi lại để
FE/architect biết, không chặn.

## 5. typecheck độc lập

```
cd frontend && npm run typecheck
> tsc -b --noEmit
EXIT=0
```
PASS, sạch.

## 6. vitest độc lập — 440/440, kèm đối chứng 2 lỗi unhandled KHÔNG PHẢI regression

```
npm run test
 Test Files  41 passed (41)
      Tests  440 passed (440)
     Errors  2 errors   ← "Unhandled Errors": TypeError workScrollRef...scrollIntoView is not a
                            function, trong Canvas.tsx:93, do jsdom KHÔNG implement scrollIntoView
                            (môi trường test, không phải bug thật)
```
**Đối chứng dương bắt buộc trước khi kết luận "không liên quan T27-1":** `git stash push -u` toàn
bộ thay đổi T27-1 (cả `types.ts` bị xoá lẫn thư mục `types/` mới, untracked), chạy lại `npm run
test` trên code GỐC (trước refactor) → **cùng 440/440 pass, cùng 2 unhandled errors y hệt**. Xác
nhận lỗi jsdom này PRE-EXISTING, không phải T27-1 gây ra. `git stash pop` phục hồi, chạy lại
typecheck (EXIT=0) + test (440/440, cùng 2 lỗi cũ) lần cuối xác nhận phục hồi sạch, không side-
effect từ thao tác stash/pop của chính tao.

## VERDICT: PASS

T27-1 là refactor thuần — 0 hành vi đổi, 0 call-site sửa (bằng chứng git diff, mạnh nhất có thể),
export set khớp tuyệt đối, 0 giá trị runtime bị mất qua barrel `export type *`, 440/440 +
typecheck sạch (tự chạy lại, không tin số FE báo). Lệch nhẹ ở số "82 file" (khai vs tao tự đếm
75-76) — không đổi verdict, ghi lại minh bạch cho architect biết khi review.

FE có thể tiếp tục T27-2 (đã sang, theo tin nhắn team-lead).
