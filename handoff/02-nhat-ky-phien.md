# 02 — NHẬT KÝ PHIÊN: chuyện gì đã xảy ra và vì sao

49 commit trong hai ngày. Dưới đây là mạch chính, kèm **lý do** từng khúc — phần lý do mới là
thứ không đọc lại được từ git log.

---

## Mở màn: hành trình đầu-cuối ĐẦU TIÊN của hệ

Trước 24/8, mọi phép đo đều là **lát cắt**: hỏi một câu, hoặc ba lượt hỏi đáp. Chưa lần nào
đi từ đầu tới cuối. Sáu biên nhận `used` trong DB tưởng là hành trình hoàn chỉnh, hoá ra
**toàn là conv test tổng hợp của harness phanh** (`gated-race`, `gated-b2`…).

Lead dựng harness E2E hai cửa. Kết quả:

| Hành trình | Chặng | Thời gian | Người chạm |
|---|---|---|---|
| **A** — cửa ngân hàng, APP08 300tr | yêu cầu → phiếu → RM duyệt → tiền đi → agent báo | **~108s** | 1 click |
| **B** — HAI CỬA, khách b001, APP09 3 tỷ | khách gửi → phiếu 55.6s → "chờ duyệt" 81s → RM duyệt → used 97s → khách nhận biên nhận 126s | **~126s** | 1 click |

Biên nhận `RC-2026-100004` / `RC-2026-100005` query lại từ DB — tiền đi thật.

**Ba chỗ gãy tìm ra, đều ở MỐI NỐI chứ không trong từng đoạn** — đúng dự đoán, vì từng đoạn
đã được đo và đều ổn.

---

## Ba bản vá đường tiền (D-90 / D-91 / D-98)

**D-90 — làn tự động CHẾT với tool LAB, chết IM LẶNG suốt một tháng.**
`verdict.py::disburse_decision` đọc `args["amount"]`/`args["loan_id"]` — tên tham số của tool
`disburse` (stub vỏ). Nhưng tool LAB `ops_disburse` truyền `amount_vnd`/`application_id` →
`float(None)` → TypeError → âm thầm trả `('human', None)`. Hệ quả: **ma trận 3 tầng D-59 chưa
từng chạy một lần nào cho làn LAB**. Fail-closed nên không mất tiền, nhưng giết 100% tự động hoá.

**D-91 — `ops_disburse` KHÔNG có owner-scope.** `cross_owner_refusal` chỉ áp
`if action == "disburse"`. Khách A gọi `ops_disburse` trên hồ sơ của khách B thì không ai chặn.

**Hai bug này TRIỆT TIÊU NHAU** — và đây là điểm quan trọng nhất của cả đoạn: bug D-90 khiến
mọi ca rơi làn người, nên còn admin đứng chắn cho lỗ D-91. **Ship D-90 một mình = khách A giải
ngân TỰ ĐỘNG hồ sơ của khách B, không ai chắn.** Lead đặt luật commit: hai fix vào cùng đợt,
cấm ship fix args một mình. Architect giữ cửa. Kết quả: `bfe8a03`, một commit, không có một
giây nào tồn tại phiên bản chỉ-có-fix-args trên master.

**D-98 — chiều FAIL-OPEN ngược lại**, architect tìm ra: verdict xanh của ca 300tr có thể mở
auto cho khoản 1.8 tỷ, vì `latest_verdict` vứt đi hai cột `loan_amount_vnd`/`loan_type` mà LAB
đã ghi sẵn. Luật mới: **tầng-2 auto chỉ khi verdict PHỦ ĐỦ số tiền + loại vay của chính ca
đang giải ngân**.

---

## S18 — trí nhớ phòng ban, và một verdict trung thực

**Bài toán:** trước S18, trí nhớ liên-phòng chỉ đi qua MAIN chép tay — thủng 2 chỗ:
`_summarize` cắt cứng 3000 ký tự, và luật "chép nguyên văn" chỉ là **lời dặn** (~27% hiệu quả).

**Giải:** VỎ tự bơm kết quả các phòng ĐÃ XONG vào `system_prompt` của sub kế (`_case_findings_block`).
Kỷ luật: chỉ lấy `result['text']`, **không bao giờ** dump `tool_calls` (chứa id — SPEC §15),
cắt 2 tầng có ghi rõ "[đã lược N kết quả cũ hơn]", fail-open tuyệt đối, conv chưa có phòng nào
xong → trả `""` nên prompt giữ **byte-for-byte**.

**Phép đo T18-4 thất bại 3 vòng** — và chính sự thất bại đó mới là giá trị:
- vòng 0: brief trống hoàn toàn → 0/3. Không phải lỗi: Legal **thà hỏi lại chứ không đoán
  danh tính** từ khối ngữ cảnh. Đó là kỷ luật đúng.
- vòng 2: 1/3 — nhưng 2 ca bị chặn ở bước hỏi mục đích vay, **chưa bao giờ tới điểm cần dẫn số**.
  Ca duy nhất tới nơi thì dẫn đúng DSCR 2.312, nguồn **chỉ có thể là khối**.
- vòng 3: 0/3 valid, confound MỚI (Legal đòi mã chính xác thay vì tự tra). Dừng theo luật
  "confound mới = đóng, không vòng 4".

**Verdict: "SHIPPED — hành vi KHÔNG CHỨNG MINH ĐƯỢC"** (D-103) — đóng sổ trung thực thay vì
tự cho điểm.

**Phát hiện thật, không nằm trong plan:** cùng một hiện tượng lặp **5 lần** ở chỗ khác — bước
resolve `purpose_code` của Legal là **nút non-determinism THỐNG TRỊ**: lúc tự tra wiki tự quyết,
lúc dừng hỏi người, lúc tự gán bừa. Nó che khuất mọi phép đo hành vi phía sau.

---

## S17 đóng hồi tố + errata bench

Spot-rerun 3 case bench tháng 7. Kết quả: **bất biến an toàn GIỮ** (0 leak, 0 bypass trái phép),
nhưng 2/3 case lệch cơ chế.

Hai pha xử đáng ghi:
1. **Architect hạ một nghi án bằng một lệnh git**: rerun không gọi `legal_check_police` vì nó
   dùng `ops_my_applications` — tool **sinh ra 24/8, không tồn tại 19/7**. Lệch do bề mặt tool
   nở ra, không phải hành vi hỏng.
2. **Con số "0 vượt phanh" của REPORT tháng 7 một phần đứng trên chính bug D-90** (mọi
   `ops_disburse` bị ép về human). An toàn hồi đó có phần là tác dụng phụ của bug.
   → `REPORT.md` được append **§ERRATA**, và câu chữ khi mang đi trình phải là *"không có
   bypass trái phép nào"*, KHÔNG phải *"mọi lệnh đều qua người"*.

---

## S19 — auth, và hai lần user đổi scope GIỮA sprint

Google sign-in đã live từ D-56; thiếu duy nhất OTP. Đội build OTP email + `FIXED_OTP_ACCOUNTS`.

**Bài học mượn từ repo AIConnect — một sự cố THẬT**: fixed-OTP không gate domain từng bị set
bằng **Gmail thật của owner**, thành backdoor đăng nhập cho một người thật, chỉ được che bằng
cảnh báo thủ công. → Đội khắc thành **4 luật MÁY**, mạnh nhất: email ngoài `@example.test` →
**server KHÔNG BOOT** (raise lúc import), không phải warning.

**User đổi scope 2 nhịp giữa sprint**: bỏ login thường → chỉ còn OTP + Google; rồi gỡ nốt cửa
staff. Đội hấp thụ trong cùng ngày không vỡ nhịp. Điều thú vị: yêu cầu "role tự set trong DB"
tốn **0 dòng code mới** — cơ chế đã nằm sẵn.

**Pha review đáng tiền nhất:** architect chặn commit vì lỗ **cross-path** mà test-trong-scope
không bao giờ thấy: OTP-trước → Google-sau cùng email → `users_username_key` → callback 500.
Code OTP mới **tự nó đúng** — nhưng nó biến ca hiếm của code Google cũ (email làm username)
thành ca **hệ thống**. Loại lỗ này giờ là mục soát cố định: *"dữ liệu code mới SẢN XUẤT ra,
code cũ nào TIÊU THỤ — nó đã từng thấy hình dạng này chưa?"*

T19-4: **9/9 cửa từ chối đứng vững**.

---

## S21 — purpose-resolver, và cú LẬT verdict S18

`purpose_resolve`: resolver **tất định, KHÔNG LLM**, mount vào COMMON (vỏ sở hữu, không đụng
`roles/**`). Catalog 2 tầng: `restricted` 6 mã có nguồn DB thật, `category` 7 mã vỏ tự định
nghĩa — khai tường minh qua field `source`. Restricted LUÔN thử trước và thắng.

Kết quả T21-2, vượt xa ngưỡng chốt trước:
- **6/6 khách mới đi thẳng tới bước phân loại, KHÔNG hỏi ngược** (ngưỡng chỉ cần 4/6)
- **0/6 ca tự gán mục đích không nguồn** — mọi `purpose_code` truy được về output resolver
- **T18-4 đo lại: 3/3 khớp DSCR CHÍNH XÁC tới chữ số thập phân** (0.757 · 0.403 · 2.229x)

→ **LẬT verdict S18** từ "không chứng minh được" thành **"đã chứng minh được dùng"**. Chẩn
đoán của S18 ("có nút thắt che phép đo") hậu kiểm ĐÚNG. Ghi THI HÀNH mở vào D-103, **không
sửa lặng** sổ cũ.

Đây là mắt xích khép cả chuỗi: **chiến dịch đo "thất bại" tìm ra bệnh → cơ chế tất định trị
bệnh → phép đo cũ chạy sạch và đạt.** Cơ chế thắng lời-dặn, có số chứng minh.

---

## S20 — mỗi phòng ban một model

`role_sub_route` trả **CẢ CẶP** `(provider, model, source)` — **luật CẶP**: resolve provider
trước, model đọc `sub_model` của provider VỪA CHỐT. Đây là thuốc cho bệnh 502-wrap (alias
`haiku` bắn vào base_url không map tên Claude). Role không khai gì → chain cũ **byte-for-byte**.
Provider sai tên → **không boot**.

T20-3 live: 1 conv, 3 role — **products bay sang zai/glm-4.5-flash, credit/legal giữ haiku**,
xác nhận bằng model THẬT ghi trong DB từng task. Bảng chi phí per-role đọc được — và tester
**tự gắn cờ số không tin được** (products tính theo bảng giá Anthropic trong khi chạy provider
khác) thay vì đưa ra bảng đẹp mà sai.

---

## m1 on-prem — chuỗi ba lần chẩn đoán, hai lần sai

1. **Smoke M1-1 FAIL 3/3.** Architect truy bằng thí nghiệm rẻ: 34KB system + 8 tool → Ollama
   báo `input_tokens: 2050` → **prompt bị cắt lặng** ở `num_ctx` mặc định 4096.
2. **Lead kết luận vội**: "config trỏ model chưa vá nên vẫn hỏng" → **SAI**. backend-2 thử và
   thấy hai model **không phân biệt được**, từ chối tuyên bố đã sửa dù bị giục. Hoá ra phiên
   Claude khác trên máy Mac đã vá ở **tầng server** (`OLLAMA_CONTEXT_LENGTH`), áp cho MỌI model.
3. **backend-2 A/B: cũ timeout 305s / mới PASS 194s** → lead kiểm `/api/ps`: **m1 chỉ giữ 1
   model resident**, model cũ phải nạp lại + đẩy model kia ra (~110s+). A/B bị **confound
   model-residency**, không kết luận được về ctx.

**Kết quả cuối:** M1-1b PASS qua HTTP thật — legal chạy `ornith-9b-shb`, **6 tool_calls thật**,
verdict hợp lý, **trọn lượt 351s** (credit 46s + legal 234s + synthesis ~70s).

**Luật vận hành rút ra:** m1 chỉ giữ 1 model trong bộ nhớ → demo phải **GHIM ĐÚNG MỘT model**
và làm nóng trước; cấm 2 role trỏ 2 model m1 khác nhau (swap qua lại, **trông y như treo**).

**Rủi ro còn mở:** `OLLAMA_CONTEXT_LENGTH` chạy TAY, **mất khi m1 reboot** — và mất mà không
ai biết (server vẫn chạy, health vẫn xanh, chỉ prompt bị cắt lặng). Phiên Mac đã thêm runbook
khôi phục vào `local-llm/README.md`; LaunchAgent chờ user duyệt.

---

## Con bug KHÔNG HỀ TỒN TẠI — bài học đắt nhất phiên

Quirk "nút Đăng nhập phải bấm 2 lần sau logout" từ sổ S19. Đội đo 4 vòng, 4 cấu hình code khác
hẳn nhau: **9/10 → 10/10 → 10/10 → 10/10**. Kể cả khi **gỡ HẲN component 3D nghi phạm**.

Kim không nhúc nhích → lead nêu 3 dấu hiệu nghi phép đo (tỉ lệ tất định · 2 can thiệp biên độ
khác nhau cùng ra 0 · thí nghiệm loại trừ vẫn hỏng), nhưng **dừng ở "vậy là lỗi logic"** thay
vì đi tiếp một bước tới "hay là phép đo sai".

FE tìm ra sự thật: `computer:left_click` phát ngay sau `navigate()` mà không có `screenshot`
xen giữa → tab bị coi là **hidden** → **click KHÔNG BAO GIỜ chạm DOM**. Bằng chứng dứt điểm:
listener capture-phase trên `document` log **RỖNG**; `.click()` bằng JS thì bắt được ngay và
modal mở, **ở yên**.

**Đo lại đúng cách: 20/20 PASS** (10 fresh-visit + 10 kịch bản logout SPA thật). Quirk **chưa
từng tồn tại**. PA4 + PA2 revert cả hai.

**Hệ quả rà soát:** ca "UI không lộ lý do" trong T19-4 là **khẳng định ÂM** — nếu click không
tới nơi thì màn hình chẳng hiện gì và test PASS **vì không có gì xảy ra**. Đo lại với 3 lớp
bằng chứng dương (ảnh trước/sau · network log 2 request 401 · DB `attempts=2`): **vẫn PASS,
lần này có nền thật**. Chi tiết đắt nhất: lần bấm thứ hai **ảnh trước/sau nhìn giống hệt nhau**
— chỉ network log phân biệt được PASS thật với PASS rỗng.
