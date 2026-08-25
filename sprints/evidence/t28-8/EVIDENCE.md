# T28-8 — câu header lúc đội đang làm · và P3-2 hoá ra là phát hiện SAI

Ngày 2026-08-25 · frontend · dispatch S28 phase 2 T28-8 (P2).

## A. Câu header (team-lead chốt: GIỮ ô nhập mở, sửa CHỮ)

`Workspace.tsx`:
```
const inputOpen = !(busy || creating);              // bám ĐÚNG điều kiện disabled của Composer
const teamWorkingLabel = inputOpen
  ? 'Đội đang xử lý… — anh/chị vẫn có thể nhắn thêm'
  : 'Đội đang xử lý…';
```
Luật: **hứa ⇒ ô nhập phải đang mở thật**. Ô nhập khoá mà vẫn hứa "nhắn thêm" thì tệ hơn im lặng.

### Đo thật trên Chrome — backend thật, 1 mẫu/giây, ca `Ca nhúng`

| thời điểm | header | ô nhập | việc thật đang diễn ra |
|---|---|---|---|
| 1.1s → 14.1s | `Đội đang xử lý…` | **KHOÁ** | MAIN chạy lượt 1 |
| 15.1s → 40.1s | `Đội đang xử lý… — anh/chị vẫn có thể nhắn thêm` | **MỞ** | MAIN xong lượt 1, sub Tín dụng cày nền |
| 41.1s → 52.1s | `Đội đang xử lý…` | **KHOÁ** | MAIN chạy lượt 2 (tổng hợp) |
| 53.1s → | `Sẵn sàng` | MỞ | xong |

Đúng cả hai chiều: có hứa khi mở, **không** hứa khi khoá. Không cần dựng cảnh giả — đây là lượt thật.

Test: `frontend/src/components/statusHeader.test.tsx` (3 test). Ca "sub cày nền" dựng bằng
full-state `status=idle` + task `running`. **Sabotage-test:** bỏ nhánh `inputOpen` → test đỏ đúng
1 ca; trả lại → xanh. Tức test có răng.

## B. P3-2 — RÚT LẠI, đây là phát hiện SAI của chính tao

Tái hiện được **đúng 12.0 giây** (badge sub `✓ xong` ở 41.1s → header về `Sẵn sàng` ở 53.1s).
Nhưng 12 giây đó **không phải trễ hiển thị**:

- DB: message assistant **thứ hai** ghi lúc `00:37:31` — đúng mốc 53s ⇒ **MAIN chạy LƯỢT 2**
  (tổng hợp kết quả sub) trong đúng khoảng 41→53s.
- Backend bắn `conversation.status=running` khi mở lượt và `idle` khi đóng
  (`backend/app/orch/main_session.py:450,473`).
- Ô nhập trong khoảng đó **khoá** — nhất quán với "đang chạy thật", không phải state kẹt.

**Sai ở đâu (T28-1):** tao so **hai phép đo ở hai thời điểm khác nhau** trên một đại lượng **dao
động** (`status` nhảy running ↔ idle giữa các lượt). `curl` bắt trúng khe `idle` giữa hai lượt,
đem so với màn hình chụp trong khe `running` → ra kết luận "hiển thị trễ".

**Luật rút ra:** đại lượng dao động phải đo **cùng lúc** hoặc **liên tục**; hai lát cắt lệch giờ
không chứng minh được lệch trạng thái.

**Không sửa gì.** Và đề xuất cũ trong T28-1 ("cho header bám tasks đã terminal") **phải bỏ** — làm
thế header sẽ báo "xong" trong lúc MAIN còn đang viết câu trả lời. Findings T28-1 đã ghi đè phần
đính chính này tại chỗ.

## C. Debris

Không tạo ca mới. Có **gửi 1 lượt chat thật** vào ca sẵn có `Ca nhúng`
(`14295053-ec3a-4152-8998-114eec35d351`) để đo — ca này thêm 1 cặp user/assistant + 1 task
`credit:done`. Để nguyên theo lệnh, gom vào lô dọn demo-hardening.
