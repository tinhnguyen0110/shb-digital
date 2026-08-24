# 05 — BÀI HỌC VÀ SỰ CỐ (đã trả giá, đừng lặp lại)

## A. PHÉP ĐO — lớp lỗi tốn thời gian nhất phiên

### A1. Con bug KHÔNG HỀ TỒN TẠI (đắt nhất)
4 vòng đo, 4 cấu hình code khác hẳn nhau (kể cả **gỡ hẳn** component nghi phạm) → **9/10, 10/10,
10/10, 10/10**. Kim không nhúc nhích.

**Sự thật:** `computer:left_click` phát ngay sau `navigate()` mà không có `screenshot` xen giữa
→ `document.visibilityState === "hidden"` → **click không bao giờ chạm DOM**.

**Ba dấu hiệu nhận ra sớm (ghi nhớ):**
1. **Tỉ lệ hỏng gần như TẤT ĐỊNH** (90-100%) — tranh chấp tài nguyên phải **DAO ĐỘNG**; hỏng
   đều đặn là chữ ký của lỗi logic **hoặc lỗi phép đo**, không phải lỗi hiệu năng.
2. **Hai can thiệp biên độ khác hẳn nhau cùng ra 0 thay đổi** = đang vặn cái núm không nối với gì.
3. Thí nghiệm loại trừ (gỡ hẳn nghi phạm) vẫn hỏng y nguyên.

**Luật:** mọi phép đo UI bằng click tool **phải chèn `screenshot` trước mỗi click**. Không có =
số đo vô giá trị.
**Phân biệt rẻ nhất** giữa "input không tới" và "logic sai": gắn listener capture-phase trên
`document`, so click-thật vs `.click()` JS. Rỗng = tầng input. Bắt được = tầng logic.

### A2. Khẳng định ÂM dễ PASS RỖNG
Test kiểu *"màn hình KHÔNG được lộ lý do"*: nếu cú click không tới nơi thì màn hình chẳng hiện
gì → **PASS vì không có gì xảy ra**, không phải vì UI kín.
**Chi tiết đắt nhất:** lần bấm thứ hai, **ảnh trước/sau nhìn GIỐNG HỆT NHAU** (lỗi đã hiện từ
lần một) — chỉ **network log** phân biệt được PASS thật với PASS rỗng.
**Luật:** khẳng định âm phải kèm **bằng chứng DƯƠNG độc lập** (network log / DB state), tối
thiểu 2 lớp không phụ thuộc nhau.

### A3. "Bằng chứng thật nhưng của PHIÊN BẢN KHÁC" (3 lần trong phiên)
- backend-2 verify bản cũ → refactor theo lệnh mới → ship không chạy lại. Bản ship có lỗi chết
  ngay, trong khi báo cáo ghi "ruff 0 lỗi + verify live thành công". **Mọi bằng chứng đều thật —
  của một phiên bản khác.**
- Sổ DECISIONS được sửa nhưng **quên đồng bộ ngược lại comment trong `providers.yaml`**.
- Tester `git checkout --` xoá mất fix chưa commit của người khác rồi **tái tạo từ trí nhớ** →
  bản tái tạo mang lại **câu kết luận cũ đã bị sửa**.

**Luật:** **verify là bước CUỐI sau cú sửa CUỐI.** Và `git diff <file>` TRƯỚC khi `git checkout --`.

### A4. Đếm đủ DELTA của "world" trước khi phân loại lệch
So số cũ với hệ mới: phải liệt kê **mọi thay đổi giữa hai thời điểm**, **kể cả thứ mình vừa đổi**.
Server chạy `--reload` nghĩa là code sống từ lúc **SAVE FILE**, không phải từ lúc commit.
Taxonomy 5 loại delta khi đối chiếu số cũ: (1) fix có chủ đích · (2) **bề mặt tool nở ra** (tool
mới sinh sau) · (3) data drift · (4) non-determinism đã biết · (5) phép đo hỏng.

### A5. Nghi TOOL trước khi nghi CODE (§6b) — cả lead lẫn FE đều nhảy cóc
Thứ tự đúng: (1) môi trường + bản thân phép đo → (2) tool + hạ tầng → (3) code sản phẩm.

### A6. n nhỏ nói dối
n=5 cho "giảm 55%", n=15 cho "chưa chứng minh được" — hồi quy về trung bình. Xem **trung vị**,
không chỉ trung bình. Chốt tiêu chí **TRƯỚC** khi thấy số, và chốt luôn **cách đếm** (mẫu nào
tính, mẫu nào void) — chọn-sau-khi-thấy-số là p-hacking.
**Void hợp lệ vs nới tiêu chí:** void phải nhận diện từ **CƠ CHẾ quan sát được**, không từ kết quả.

---

## B. HẠ TẦNG DÙNG CHUNG

### B1. Server-lease (D-107) — án run3 chết
Kickoff sprint mới trong khi phép đo cũ còn sống → implementer save file → `--reload` **cắt ngang
task MAIN đang chạy** → run3 chết câm 602s.
**Luật:** trạng thái "ai cầm `:8888`" nằm ở MỘT chỗ (architect). Phép đo sống ⟺ không save vào
`backend/app/**` hoặc `roles/**`. Chiều ngược cũng vậy. **Mọi câu "server rảnh" phải nói rảnh
CHO VIỆC GÌ** — chính câu "rảnh" mơ hồ là nửa gốc sự cố.

### B2. Worker mồ côi giữ port (D-74) — gặp 3 lần, có cả "thế hệ hai"
Sau `pkill`, port vẫn bị giữ bởi tiến trình con `multiprocessing-fork` không match pattern.
Lần tệ nhất: relaunch FAIL CÂM và **thằng trả lời health-check là worker mồ côi mang env CŨ**.
**Luật:** "health OK" **không chứng minh** "đúng process". Soát `ss -ltnp` + env qua `/proc`,
kill theo PID cụ thể. **Port lạ đang LISTEN mà không rõ chủ → HỎI trước, đừng coi là debris.**

### B3. Đua DB test
2 người chạy full suite cùng lúc trên `shb_test` → 3 lần chạy 3 kết quả. **Nhắn trước khi chạy
full suite.**

### B4. Ca thật rải debris lên khách demo (3 lần cùng bệnh: #182, #214/#215, #217)
Mọi eval chạy ca thật đều ghi `assessments` mới, mà `latest_verdict` lấy **mới nhất theo owner**
→ một lần thẩm định xấu cũ **đè mọi ca sau** của cùng khách. Vá từng row là đuổi ruồi.
**Cơ chế:** `reset_bench_fixtures` reset assessment khách demo về seed, theo **QUY TẮC**
(`^C0\d+$` trừ pathology) chứ không phải whitelist vá tay từng vòng.
**Nợ còn mở:** C9xx nằm ngoài vùng reset.

### B5. Đổi DB dùng chung mà không báo → án oan
Lead xoá 2 row có chủ đích, chỉ báo architect. Tester thấy "data biến mất" và mở điều tra.
**Luật:** đổi DB dùng chung phải báo MỌI người đang đo trên đó.

---

## C. ĐIỀU PHỐI

### C1. Single-writer (D-106) — trị gốc 4 vụ lệnh chéo trong một giờ
Gốc: **2 nguồn lệnh, 1 hàng đợi**. Lead và architect cùng phát lệnh cho tester.
**Luật:** hàng đợi đo lường của tester chỉ nhận lệnh từ **architect**. Lead muốn đổi ưu tiên →
nhắn architect. Đường khẩn có tên: architect vắng → lead phát trực tiếp kèm nhãn
`[OVERRIDE-DIRECT]` + báo sau (để single-writer không thành single-point-of-failure).

### C2. Chuỗi API 529 — architect chết ~12 lần trong 1.5h
Chỉ mình architect hỏng, 3 teammate khác cùng Opus vẫn chạy → **phiên 22h, ngữ cảnh quá lớn**,
mỗi request nặng hơn nên dễ bị từ chối khi máy chủ đông.
**Xử:** không spam retry; gom sẵn "lô chờ" vào MỘT tin nhắn để khi hồi làm được một mạch. Cuối
cùng user cho tắt và spawn architect mới (nhẹ) — **phải có xác nhận rõ của user** (§2).
**Không mất gì** vì mọi thứ quan trọng đã push `private`.

### C3. `git add -N .` — cửa hậu tương đương `git add -A`
Chính playbook architect dạy làm vậy ở bước review → quét `demo/*.mp4` 11MB thành intent-to-add.
**Đã bịt bằng lệnh không đụng index** + dòng cấm ghi thẳng vào playbook kèm án thật.
**Luật:** add theo path tường minh; soát `git diff --cached --stat` trước mọi commit.

### C4. Số hiệu D-NN do người COMMIT cấp, không phải người viết entry
Trùng số trong **tên hàm test** thì guard `test_decisions_no_duplicate_ids` **không bắt được** —
phải `grep -rn 'D-<số>'` mọi bề mặt.

---

## D. THIẾT KẾ

### D1. Cơ chế thắng lời dặn — có SỐ
| Cách | Hiệu quả đo được |
|---|---|
| Tool **TỪ CHỐI** trả kết quả sai | ~100% |
| Đổi **hình dạng dữ liệu** (vỏ ghi đè `owner_id`) | cả một lớp lỗi biến mất |
| Bơm dữ kiện + nhắc | yếu, khó chứng minh |
| Luật trong SKILL (lời dặn) | **~27%** |
Ranh giới thật: **"làm cho cái sai BẤT KHẢ"** vs **"dặn agent đừng sai"**.

### D2. Đổi-phân-bố-input — lớp lỗ chỉ review-lân-cận mới thấy
Code mới **tự nó đúng** nhưng biến ca hiếm của code cũ thành ca **hệ thống**.
Câu hỏi soát cố định: *"dữ liệu code mới SẢN XUẤT ra, code cũ nào TIÊU THỤ — nó đã từng thấy
hình dạng này chưa?"*

### D3. Sổ quan sát vs dữ liệu quyết định (D-117)
**Sổ MÔ TẢ việc đã xảy ra → TÁCH khỏi transaction** (người ghi chép rơi bút thì cuộc họp vẫn tiếp).
**NGOẠI LỆ CỐ Ý:** `receipt` của tool gated **PHẢI cùng tx** với claim — nó không mô tả, nó
**QUYẾT ĐỊNH** việc đó có được xảy ra lần nữa không. Tách ra = **cửa sổ nhân đôi tiền**.

### D4. Fail-closed phải kiểm tra HƯỚNG, không copy khuôn
Hai cận của cùng một ma trận có thể fail **ngược hướng nhau**: cận trên lỗi → lùi về giá trị
bounded; cận dưới lỗi → về **0**. Copy khuôn máy móc = **fail-OPEN đội lốt fail-closed**.

### D5. Bề mặt dùng chung vỏ↔LAB (D-115)
Bảng `assumptions` được **cả vỏ lẫn LAB** đọc. 4 khoá byte/AST-identical khoá **CODE**, không
khoá **DỮ LIỆU**. → Thêm key tự do; **đổi/xoá key đang có phải `grep roles/**` trước.**

### D6. Ingress không import orch/store (D-116, vớt từ PR#9)
Tầng nhận dữ liệu ngoài **cố ý không đụng lớp điều phối** → tệ nhất chỉ đẻ conv rác, **không
chạm được đường duyệt/giải ngân**. Áp cho MỌI cổng vào tương lai.

### D7. Boot-refuse thay warning
Env sai (email ghim ngoài `@example.test`, provider sai tên) → **server KHÔNG BOOT**, raise lúc
import. Học từ án AIConnect: `FIXED_OTP_EMAIL` từng bị set bằng Gmail thật → backdoor người
thật, chỉ được che bằng cảnh báo thủ công. **Warning chính là cái hố họ ngã.**

### D8. Sổ sách phụ TRÔI khỏi code mà không có cơ chế bắt
`bench/README.md` mang 2 blocker CHẾT (bảng đã tồn tại; bug đã vá) → người sau đi điều tra hai
con ma. `ROADMAP.md` dừng ở S13 trong khi tự khai "cập nhật cùng commit đóng sprint".
`MAIN_SKILL` ghi `income_override`, tên thật `income_override_vnd`.
→ **Guard máy** (`test_prompt_schema_drift.py`, commit `26c837e`) + bắt cập nhật ROADMAP trong
checklist đóng sprint. **Guard mới phải được kiểm bằng cách chạy trên trạng thái ĐÃ BIẾT KẾT
QUẢ** — thước T22-6 từng chạy ra RỖNG mà trông như "sạch" (false-negative), tester bắt được.

---

## E. VĂN HOÁ — thứ làm hệ này đo được thật

- **S18 đóng bằng verdict "SHIPPED — KHÔNG CHỨNG MINH ĐƯỢC"** thay vì tự cho điểm. S21 **LẬT**
  verdict đó có ngày tháng, ghi mở, **không sửa lặng chữ cũ**.
- **Architect tự nhận lỗi điều phối vào sổ** (D-107) và tự thú một vi-phạm-suýt kèm câu:
  *"lần này cái cứu tao là MAY chứ không phải cơ chế."*
- **backend-2 từ chối tuyên bố "đã sửa"** khi phép thử của chính nó không phân biệt được hai
  trường hợp — dù bị lead giục và đã có bằng chứng.
- **Tester tự khai sự cố mình gây ra** (`git checkout` xoá việc người khác) + tự khai bản tái
  tạo là "từ trí nhớ, đề nghị người khác đối chiếu".
- **FE báo "leak đã fix nhưng quirk gốc VẪN CÒN"** thay vì nhận công nửa vời.
- **Lead sai và rút lại công khai nhiều lần**: "vượt trần pháp lý 5 lần" (số lab, không phải
  chính sách) · "config trỏ model chưa vá" (đã vá tầng server) · "gộp vai là khuyết tật" (là
  lựa chọn demo có chủ đích) · "copilot RM tiết kiệm hàng giờ gom dữ liệu" (ngân hàng đã có
  công cụ gom).

> Một đội dám ghi "tao đã sai" vào sổ là đội đo được thật.
