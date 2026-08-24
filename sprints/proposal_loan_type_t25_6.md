# PROPOSAL T25-6 — Hợp nhất nguồn `loan_type` cho 2 đường gated

**Trạng thái:** ĐỀ XUẤT, chờ lead duyệt. Không code gì cho tới khi duyệt (plan S25 §T25-6).
**Người viết:** backend · **Ngày:** 24/8 · **Nền:** D-120 (owner-crossover + type-skip), D-98, D-139.

---

## 0. TL;DR — khuyến nghị

**KHÔNG thêm cột `loans.loan_type` trong S26.** Lý do không phải chi phí kỹ thuật (rẻ, N1-an-toàn)
mà là **không có nguồn sự thật để điền**: LAB seed không có loại vay cho `loans`, và map qua owner
chỉ phủ **7/26 khoản (27%)**. Một cột điền được 27% còn tệ hơn cột vắng, vì `_verdict_covers_amount`
**bỏ qua điều kiện type khi một phía None** — nên hệ sẽ siết 27% và bỏ qua 73% mà **nhìn từ ngoài
không phân biệt được ca nào là ca nào**. Đó đúng là dạng "phủ 27% mà trông như phủ hết".

**Đề xuất thay thế (Phương án D):** làm cho việc BỎ QUA trở nên **hiện hình và đếm được** trước —
rẻ, không migration, không đụng LAB, không làm trôi money-test. Khi nào có nguồn type thật cho
`loans` (ngân hàng thật / LAB bổ sung) thì thêm cột là việc 1 sprint, và lúc đó nó điền được 100%.

---

## 1. Đề bài (nhắc lại cho người đọc sau)

`disburse_decision` tầng-2 auto đòi verdict **phủ đủ** ca đang giải ngân: đủ số tiền **và** đúng
loại vay. Nhưng điều kiện loại vay chỉ áp khi **CẢ HAI phía cùng xác định**
(`app/orch/verdict.py::_verdict_covers_amount`):

```python
v_type = verdict.get("loan_type")            # từ assessments — LUÔN có
d_type = verdict.get("disburse_loan_type")   # từ hồ sơ ĐANG giải ngân
if v_type and d_type and v_type != d_type:
    return False
```

`d_type` đến từ đâu (`latest_verdict`):

| đường | resolve owner qua | `disburse_loan_type` | so type? |
|---|---|---|---|
| `application_id` (`ops_disburse`) | `applications.owner_id` | `applications.loan_type` ✅ | **CÓ** |
| `loan_id` (`disburse`) | `loans.owner_id` | `loans` **không có cột loại vay** → `None` | **BỎ QUA** |

## 2. Đo thật (không giả định)

| phép đo | số |
|---|---|
| phiếu `approvals` thật | **73** |
| — đường `disburse` (chỉ `loan_id`) | **61 (84%)** ← đường bị bỏ qua type |
| — đường `ops_disburse` (có `application_id`) | 12 |
| `loans` | 26 dòng · `applications` | 10 dòng |
| owner có mặt ở CẢ hai bảng | 5 |
| từ vựng loại vay | chỉ **2 giá trị**: `consumer`, `secured` |
| file test chạm đường tiền | **27** |

**Phép đo quyết định — backfill qua owner phủ được bao nhiêu:**

```
tong loans                                  = 26
KHONG map duoc (owner khong co application) = 19   ← 73%
map DUY NHAT (1 type)                       =  7   ← 27%
NHAP NHANG (>1 type)                        =  0
```

Tin tốt: **không có ca nhập nhằng** — chỗ nào map được thì map duy nhất. Tin xấu: **73% không map
được vì owner đó không có hồ sơ nào**, không phải vì thuật toán yếu.

**Và gốc rễ:** `seed_from_lab.py:40` seed `loans` bằng danh sách cột tường minh
`["loan_id","owner_id","principal","outstanding","monthly_payment","status"]` — **LAB nguồn không
có loại vay cho khoản vay**. Mọi giá trị điền vào cột mới sẽ là VỎ **bịa ra**, không phải dữ liệu.

## 3. Rủi ro N1 / LAB (đã soát, không đoán)

`grep loans roles/**` → LAB chỉ **ĐỌC** `loans`, và đọc bằng **danh sách cột tường minh** (không
`SELECT *`), không có `INSERT INTO loans` nào. ⇒ **Thêm cột vào `loans` là N1-an-toàn**: không
labpack nào nhìn thấy hay gãy. Rào cản KHÔNG nằm ở N1 — nằm ở chỗ không có gì để điền.

## 4. Các phương án

### A. Thêm `loans.loan_type` + backfill từ `applications` qua owner
- **Được:** đường `loan_id` có type → điều kiện type áp cho 84% lưu lượng.
- **Mất:** chỉ điền được **7/26**; 19 khoản còn NULL → vẫn skip. Tệ hơn: giờ **hai lý do skip khác
  hẳn nhau** (chưa có cột / có cột nhưng NULL) trông y như nhau từ ngoài.
- **Chi phí:** migration + backfill + `_restore` trong `seed_from_lab` (bảng bị TRUNCATE mỗi lần
  reseed — bài học D-121) + soát 27 file test.
- **Rủi ro thật:** VỎ bịa dữ liệu nghiệp vụ rồi hệ ra quyết định TIỀN dựa trên nó.

### B. Suy `loan_type` từ `purpose`
- **Chặn ngay:** `purpose_resolve(conn, text, loan_type=None)` hiện **`del loan_type`** — nó NHẬN
  tham số này nhưng chưa dùng. Quan hệ đang là *type → purpose (chưa dùng)*, không phải ngược lại.
  Suy ngược purpose → type là **thuật toán MỚI**, đoán từ chữ tự do, để quyết định tiền. Không nên.

### C. Bỏ đường `loan_id` (bắt `disburse` đòi `application_id`)
- **Chặn ngay:** 61/73 phiếu thật đi đường này, và `roles/operations/functions.py:352` ghi rõ
  `disburse` (loans-based) là **"đường DEMO CHÍNH"**. Bỏ = gãy demo + gãy phần lớn money-test.
  Đây là phương án đúng về mặt mô hình dữ liệu nhưng sai thời điểm.

### D. ★ Không thêm cột — làm việc BỎ QUA thành hiện hình + đếm được
1. `latest_verdict` trả thêm `type_check: "enforced" | "skipped_no_source"` (thuần dẫn xuất, 0 cột mới).
2. `disburse_decision` ghi trạng thái đó vào `reason` của phiếu — kiểm toán đọc phiếu là biết ca này
   **có** hay **không** được đối chiếu loại vay, thay vì phải suy từ việc nó đi đường nào.
3. `shadow_reviews` đã có `verdict_scope`; thêm `type_check` cùng chỗ → **đếm được** tỉ lệ ca bị skip.
- **Được:** trung thực ngay, rẻ, 0 migration, 0 rủi ro N1, không bịa dữ liệu; và nó **tạo ra con số**
  để quyết định A sau này có đáng hay không.
- **Mất:** không siết chặt thêm hôm nay — nhưng A cũng không siết được 73% kia.

### E. Sửa 1 lỗ nhỏ có sẵn (làm kèm bất kỳ phương án nào — rẻ)
`latest_verdict` hiện chỉ đọc `applications` khi `loan_id` **không** resolve được owner:
```python
if loan_id: ...                       # resolve owner
if not owner_id and application_id:   # ← chỉ chạy khi đường trên TRƯỢT
```
Nên khi caller đưa **CẢ HAI** id, `disburse_loan_type` vẫn `None` **dù type đang nằm sẵn trong tầm
tay**. Hôm nay hiếm gặp (đo: 0 phiếu có cả hai), nhưng đây là bug im lặng chờ ngày ai đó gửi kèm
cả hai id rồi tưởng type đã được kiểm. Sửa: luôn tra `applications.loan_type` khi có
`application_id`, độc lập với việc owner đã resolve xong hay chưa. ~3 dòng.

## 5. Khuyến nghị

**D + E ngay (S26, nhỏ) · A khi có nguồn type thật · B loại · C để dành cho lúc mô hình dữ liệu
được làm lại đàng hoàng.**

Luật rút ra, cùng họ với D-134/D-139: *khi hệ không kiểm được một điều kiện, thứ phải làm trước
không phải là bịa dữ liệu cho đủ điều kiện, mà là **nói ra rằng mình không kiểm** — rồi đếm xem
chuyện đó xảy ra bao nhiêu lần.* Có con số rồi mới biết A có đáng hay không.

## 6. Câu hỏi cần lead/sếp chốt

1. LAB có thể bổ sung loại vay cho `loans` ở seed đời sau không? (Có → A thành khả thi và điền 100%.)
2. Nghiệp vụ: một khoản vay đã giải ngân có **buộc** phải cùng loại với hồ sơ đã thẩm định không,
   hay lệch loại là chuyện hợp lệ? Nếu hợp lệ thì điều kiện type sai từ đầu, không phải thiếu dữ liệu.
3. Có chấp nhận D là "đủ" cho vòng thi, hay bắt buộc phải siết cứng trước Đà Nẵng?
