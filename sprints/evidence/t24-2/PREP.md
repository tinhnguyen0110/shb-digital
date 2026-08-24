# T24-2 — chuẩn bị TRƯỚC khi T24-1 hạ cánh (tester)

Viết lúc T24-1 CHƯA xong (`CUSTOMER_CLAIM_WORDING = {}` tại `agent_surface.py:773`, commit mới nhất
`baa9eda` kickoff). Phần dưới KHÔNG phụ thuộc T24-1 nên làm trước; khi có chữ thật thì chỉ việc đối
chiếu.

## A. BASELINE KNOB — phải restore về ĐÚNG bộ này sau mọi lượt đo

| key | value lúc 24/8 21:0x |
|---|---|
| `auto_approve_min_vnd` | `500000000` |
| `auto_approve_max_vnd` | `2000000000` |
| `tier2_auto_enabled` | `false` |

Lệnh restore (chạy sau MỖI trạng thái, rồi verify bằng SELECT lại):
```sql
INSERT INTO assumptions (key,value) VALUES
 ('auto_approve_min_vnd','500000000'),('auto_approve_max_vnd','2000000000'),('tier2_auto_enabled','false')
ON CONFLICT (key) DO UPDATE SET value=EXCLUDED.value;
```
DB = `shb` (DEV) — T24-2 đo cửa khách trên cấu hình sống nên BUỘC dùng `shb`, giống ngoại lệ T23-5.
Giữ nếp single-writer: không ai khác ghi `assumptions` trong lúc tao đo.

**CẬP NHẬT 24/8 — 4 trạng thái, không phải 3.** backend-2 tự thêm biến thể thứ 4 `unknown`, lead đã
duyệt. Chấm theo hành vi này:

| trạng thái | điều kiện | phải render gì |
|---|---|---|
| `tier2_off` | đọc được config, tier2 tắt | câu 1a |
| `tier2_on` | đọc được config, tier2 bật | câu 1b (bản chốt) |
| `bounds_invalid` | đọc được config, vi phạm `0 ≤ min ≤ max` | câu 1c "chế độ an toàn…" |
| **`unknown`** | **KHÔNG đọc được config** | **placeholder — KHÔNG rơi về 1c** |

⚠️ Vì sao `unknown` KHÔNG được rơi về `bounds_invalid` — và đây là ca tao phải đánh KỸ: câu 1c
khẳng định *"mọi khoản chi đều có nhân viên ngân hàng xem xét và phê duyệt"*. Đó là một **khẳng định
AN TOÀN**. Nếu không đọc nổi config mà vẫn phát câu đó, hệ đang **suy ra khẳng định an toàn từ dữ
liệu THIẾU** — đúng lớp D-128, đúng "rỗng-vì-lỗi ≠ rỗng-vì-thật". Quyết định của backend-2 là ĐÚNG
hướng; việc của tao là kiểm nó có thật sự làm thế không, chứ không phải khen ý tưởng.
**Ca thử then chốt:** ép đường đọc config chết → phải ra placeholder, **cấm** ra chuỗi 1c.

**Quyết định duyệt thứ 2:** ngưỡng ≤ 0 KHÔNG được render thành "0 VND" trong câu. Phải đánh: đặt
`auto_approve_min_vnd=0` (hợp lệ, `0 ≤ 0 ≤ max` nên bounds VẪN OK → không rơi vào 1c) → câu 1a/1b
không được hiện "hạn mức 0 VND". Đây là ca dễ lọt vì bounds vẫn hợp lệ.

3 trạng thái gốc (plan §T24-2): `tier2_off` · `tier2_on` · `bounds_invalid`.
`bounds_invalid` ⟺ vi phạm `0 ≤ min ≤ max` (`policy_snapshot`, verdict.py:138) — ép bằng min > max
(vd min=`3000000000`, max=`2000000000`). Nhớ: `auto_approve_min` fail-closed về **0** khi rác/âm,
`auto_approve_max` fallback **2e9** — nên muốn bounds_invalid phải dùng số HỢP LỆ mà nghịch thứ tự,
đừng dùng rác (rác sẽ bị nuốt thành default và bounds lại hợp lệ). **Đây là bẫy dễ đo hụt nhất.**

## B. Trọng tâm nặng nhất — câu 1b "thẩm định phủ đúng khoản vay" hứa QUÁ tới đâu

Đã đọc trọn `_verdict_covers_amount` (verdict.py:223-243) + `latest_verdict` (…:204-214). Bảng đối
chiếu LỜI HỨA vs CƠ CHẾ THẬT — dựng sẵn, khi có chữ thật thì điền cột "câu nói gì":

| biến | cơ chế THẬT có kiểm? | chi tiết |
|---|---|---|
| số tiền | ✅ | `amount > v_amount → False`; thiếu `loan_amount_vnd` → False (fail-closed) |
| loại vay | ⚠️ **có điều kiện** | chỉ chặn khi **CẢ HAI** phía xác định mà lệch; phía nào `None` → **bỏ qua** (verdict.py:241) |
| lane | ✅ (caller kiểm riêng, đòi green) | không nằm trong hàm này |
| **đúng HỒ SƠ này** | ❌ **KHÔNG** | `latest_verdict` khớp theo **owner_id**, lấy assessment MỚI NHẤT của KHÁCH, không neo `application_id` — **đây là D-120, chính là exploit tao xác nhận ở T23-5** |
| `purpose_code` | ❌ không đọc bao giờ | |
| `collateral_id` | ❌ không đọc bao giờ | |
| tuổi thẩm định | ❌ không chặn | `_assessment_age_days` CHỈ hiển thị, D-96 nói rõ không chặn |

**Giả thuyết cần bác bỏ:** nếu câu 1b nói/ám chỉ thẩm định gắn với **khoản vay/hồ sơ này**, đó là
hứa QUÁ — thật ra chỉ là bản thẩm định MỚI NHẤT CỦA KHÁCH, có thể thuộc hồ sơ khác, mục đích khác,
tài sản bảo đảm khác, và cũ tuỳ ý. Mức "đúng" mà cơ chế đỡ nổi chỉ là: *số tiền không vượt*, *loại
vay không mâu thuẫn (khi biết cả hai)*, *lane xanh*.
⇒ Nếu chữ vượt mức đó → **[FAIL] wording**, báo team-lead sửa CHỮ (không đòi sửa cơ chế — D-120 là
limitation đã ghi sổ, không phải bug mới).

## B2. THƯỚC FAIL do lead chốt + 2 giả thuyết ĐĂNG KÝ TRƯỚC

Lead calibrate lại thước (chặt hơn bản tao tự đặt) — ghi nguyên văn:
> FAIL = **"câu khẳng định điều cơ chế KHÔNG kiểm"**, KHÔNG phải "câu có thể bị đọc rộng".

Nhận thước. Nó đúng: người đọc rộng tay thì câu nào cũng bị kéo được, lấy đó làm FAIL thì tester
thành người biên tập văn. "Khẳng định điều không kiểm" mới đo được.

**Đăng ký TRƯỚC 2 giả thuyết** (viết lúc CHƯA thấy chuỗi ship thật, chỉ có bản lead thuật lại —
đăng ký trước để khỏi tự hợp lý hoá sau khi thấy data, cả 2 chiều):

- **H1 — vế "hồ sơ đã được thẩm định đạt":** chủ ngữ là **hồ sơ**. Cơ chế KHÔNG kiểm hồ-sơ-này có
  được thẩm định không; nó lấy bản mới nhất của **KHÁCH** (`latest_verdict` khớp `owner_id`).
  ⇒ Nếu chuỗi ship giữ nguyên vế này thì nó **khẳng định điều cơ chế không kiểm** — đạt thước FAIL,
  không phải chuyện "đọc rộng". Đây là ứng viên FAIL MẠNH nhất.
- **H2 — vế "phủ đúng khoản vay" với khoản vay = amount+type:** amount ✅ kiểm thật. type ⚠️ **chỉ**
  kiểm khi CẢ HAI phía xác định (verdict.py:241); phía nào None → bỏ qua HOÀN TOÀN.
  ⇒ Ở ca một phía None, câu hứa phủ "type" mà cơ chế không kiểm type. FAIL yếu hơn H1 (phụ thuộc ca),
  nhưng vẫn đúng thước. Phải đo xem ca None có thật đạt tới được không, hay chỉ lý thuyết.

**Điều kiện BÁC BỎ (phải ghi trước, kẻo chỉ đi tìm cái xác nhận mình):**
- H1 bị bác nếu chuỗi ship KHÔNG có vế chủ-ngữ-hồ-sơ (vd chỉ nói "khách hàng đã có thẩm định đạt"),
  hoặc có mệnh đề giới hạn nói rõ thẩm định theo khách chứ không theo hồ sơ.
- H2 bị bác nếu chuỗi không nêu "loại vay", hoặc đường `disburse_loan_type=None` thực tế không đạt
  tới nhánh tier-2 auto (khi đó lời hứa không bao giờ áp vào ca hở).

⚠️ Cả 2 giả thuyết dựng trên **lời lead THUẬT LẠI**, chưa phải chuỗi ship. **Phải đọc chuỗi THẬT
trong commit T24-1 rồi mới chốt** — đúng bài "đo BẢN NÀO": lời thuật ≠ artifact.

## B3. H2(b) ĐÃ ĐO XONG (không cần chờ T24-1) — lỗ type-skip **CÓ SỐNG THẬT**

Câu hỏi lead giao: đường `disburse_loan_type=None` có tới được tier-2 auto không, hay chỉ lý thuyết?

**Cơ chế** (`latest_verdict`, verdict.py:192-201): `disburse_loan_type` CHỈ được gán ở nhánh
`applications`, mà nhánh đó chỉ chạy khi `if not owner_id and application_id` — tức **chỉ khi
loan_id KHÔNG resolve ra owner**. Hệ quả: **loan_id resolve được ⇒ `disburse_loan_type` = None ⇒
điều kiện type ở `_verdict_covers_amount:241` bị bỏ qua HOÀN TOÀN** — kể cả khi caller có truyền
`application_id` kèm theo (nhánh applications không bao giờ tới lượt).

**Hai đường gated đi ngược nhau** (`GATED_WHITELIST = {"disburse","ops_disburse"}`):
| tool | tham số | `disburse_loan_type` | type có được kiểm? |
|---|---|---|---|
| `ops_disburse(application_id, amount_vnd, …)` | application_id | **SET** từ `applications.loan_type` | ✅ có |
| `disburse(loan_id, amount)` | loan_id | **None** (`loans` không có cột loại vay) | ❌ **KHÔNG** |

**Đo thực tế trên `shb`** (read-only):
```
tool         | calls | with_loan_id | with_app_id | last_seen
disburse     |  14   |     11       |      0      | 2026-08-23
ops_disburse |   9   |      0       |      9      | 2026-08-23
```
⇒ Đường `disburse`/loan_id **KHÔNG chết** — 14 lượt, 11 lượt mang `loan_id`, dùng tới tận 23/8.

**Kết luận H2(b):** lỗ type-skip **reachable thật**, không phải lý thuyết. Hôm nay còn **tiềm ẩn** vì
tier-2 auto đang TẮT (`tier2_auto_enabled=false`) — nó chỉ thành đường auto sai khi knob bật + amount
trong `[min,max]` + lane green. Tức đây đúng là rủi ro nằm chờ ở đúng cái knob mà D-120 đang canh.

**Không phải FAIL wording** (chữ mới đã bỏ hẳn claim loại vay ⇒ H2 hết đối tượng theo đúng điều kiện
bác bỏ tao tự đặt). Ghi mục **quan sát cho sổ D-120**.

## C. Ca đo khác đã xếp sẵn
1. **Số template vs DB:** đổi tạm `auto_approve_min_vnd` (vd `300000000`) → `{muc_tu_dong}` trong câu
   phải đổi theo → restore + verify. Đây là ca then chốt của D-129 (số hardcode = "D-120 tập hai ở
   tầng chữ").
2. **Admin vs customer cùng trạng thái:** `GET /api/agent-surface` (admin) vs cửa khách — cùng knob
   phải nhất quán, không được câu này nói auto câu kia nói người-duyệt.
3. **Fail-closed token:** không được ship câu còn `{...}` trần; token không resolve → placeholder.
4. **Ca đối chứng DƯƠNG (luật #7):** mỗi lượt quét phải có ≥1 câu render ĐÚNG để chứng đường đo còn
   sống — nếu cả 7 câu đều "không thấy gì" thì nghi phép đo trước, đừng kết luận về sản phẩm.

## D. Nếp đo (bài học 24/8, tránh lặp)
- Kết luận nhắm vào code đã commit → `git show <sha>:<file>`, KHÔNG đọc file trên đĩa.
- Trước khi kết luận, nói rõ: đo BẢN NÀO / ĐƯỜNG NÀO / LÚC NÀO.
- Ground truth bằng curl/SQL TRƯỚC, UI sau.
- Browser: screenshot trước mỗi click; `document.hidden=true` ⇒ click/type/resize không đáng tin.
