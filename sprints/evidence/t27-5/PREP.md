# T27-5 — tiêu chí đo TRƯỚC KHI THẤY DATA (tester)

Viết lúc T27-1..4 CHƯA có DONE. Đọc trọn `0cc7584` §T27-5 + toàn plan + `handoff/07-runbook-demo.md`
(nguồn 9 mục checklist A mà T27-4 tự động hoá).

---

## A. T27-4 `demo_preflight.py` — "kiểm cái-dùng-để-kiểm" (đúng nghề tester)

Rủi ro lớn nhất của MỘT SCRIPT KIỂM TRA là **xanh giả** — báo PASS khi thực ra thiếu. Không đủ để
chạy nó 1 lần thấy xanh rồi gật; phải **ép nó đỏ đúng chỗ, đúng lý do**, rồi phục hồi.

### A1. Ca LÀNH — chạy trước, làm baseline
Chạy trên máy hiện tại (nếu đang đúng kịch bản demo) → kỳ vọng PASS phần lớn. Ghi lại đầy đủ output
để so sánh khi ép bẩn — **thứ thay đổi giữa lành/bẩn phải ĐÚNG NGUYÊN NHÂN tao ép**, không lệch chỗ.

### A2. 2-3 ca BẨN — chọn theo tiêu chí RẺ + AN TOÀN + PHỤC HỒI ĐƯỢC
Không được chạm `roles/**` (N1). Không được phá cửa sổ đóng-băng nếu backend-2/khác đang ghi. Ứng
viên (chốt khi thấy script thật, có thể đổi):

| ca bẩn | cách ép | cách phục hồi | rủi ro |
|---|---|---|---|
| knob lệch kịch bản | `UPDATE assumptions SET value=... WHERE key='tier2_auto_enabled'` | restore + verify SELECT (đúng nếp cũ) | thấp, đã quen tay |
| doorbell env bật/tắt sai kịch bản | restart uvicorn với/không `SHB_DOORBELL_URL` (đã có kinh nghiệm T26-5, biết cả bẫy worker mồ côi) | restart lại KHÔNG set, verify env rỗng trên pid giữ port | trung bình — đụng server, cần soát freeze trước/sau |
| HF cache "lạnh" | đổi `HF_HOME`/`TRANSFORMERS_CACHE` env tạm thời cho MỘT lệnh gọi script (không đụng cache thật, không xoá gì) | không cần phục hồi gì (chỉ env của 1 lần gọi) | thấp nhất — không đụng state chung |
| server không chạy | **KHÔNG chọn** — nếu :8888 đang phục vụ đo khác thì không được tắt | — | cao, loại trừ trừ khi cửa sổ cho phép |

**Luật cho MỌI ca bẩn:** dựng xong phải kiểm output script **nêu đúng tên mục hỏng** (không chỉ
"có lỗi") — đây mới là thứ phân biệt "script kiểm thật" với "script luôn đỏ khi có gì đó lạ".

### A3. Ca đối chứng — chạy LẠI ca lành SAU KHI phục hồi mỗi ca bẩn
Xác nhận phục hồi đúng: script trở lại PASS ở ĐÚNG mục vừa ép hỏng, không mục nào khác đổi trạng
thái ăn theo (side-effect từ thao tác phục hồi của chính tao).

### A4. Chuẩn đọc output — theo đúng thiết kế
Dispatch nói: "bảng PASS/FAIL/MANUAL từng mục, exit code theo PASS-tất-cả-mục-máy-kiểm-được".
⇒ **MANUAL không được tính vào exit code** — nếu 1 mục MANUAL (vd OTP-rate-limit "chỉ in nhắc")
làm script thoát non-zero thì đó là lỗi thiết kế, phải báo. Kiểm bằng `echo $?` sau mỗi lần chạy,
không suy từ output nhìn mắt.

---

## B. T27-2 — guard đa-instance ĐỔI KIẾN TRÚC, không phải regression

**Cảnh báo tự nhắc:** ở S25 guard là *"diff-config → NÉM"*. T27-2 đổi hẳn mô hình thành *"mỗi
instance tự mang config riêng"* — nghĩa là **hành vi diff-config giờ phải THÀNH CÔNG** (không ném
nữa), vì đó chính là mục đích refactor. Nếu tao mang tư duy "diff-config phải ném" từ S25 sang đây
mà báo FAIL thì tao đang chấm sai bài — **kiểm tra ĐÚNG Ý ĐỊNH mới, không rập khuôn kỳ vọng cũ.**

**5 ca guard cũ (S25) — verify lại theo ĐÚNG tinh thần, không đúng chữ:**
| ca cũ | ý định gốc | dưới kiến trúc mới, còn giữ được không? |
|---|---|---|
| same-config OK | 2 instance cùng config không xung đột | phải còn — trường hợp riêng của "mỗi instance tự mang config" |
| diff-config NÉM | ngăn 1 instance âm thầm đè config instance khác | **Ý ĐỊNH THẬT** (không đè lẫn nhau) phải còn, nhưng **CƠ CHẾ đổi**: không ném nữa mà mỗi instance độc lập — kiểm bằng cách instance A vẫn dùng ĐÚNG config A dù B mount sau với config khác |
| unmount-không-phải-cuối | config không reset sớm | dưới kiến trúc per-root có thể KHÔNG CÒN Ý NGHĨA (mỗi instance có config riêng, không còn "instance cuối" chia sẻ) — xác nhận bằng đọc code trước khi kết luận đây là "test thừa" hay "vẫn cần" |
| thứ tự ngược | như trên | như trên |
| top-level unmount không tồn tại | API shape | kiểm lại API shape mới có đổi không |

**Ca MỚI bắt buộc — 2-instance-2-config PHẢI CHẠY ĐƯỢC:** mount 2 widget cùng trang, `apiBase` khác
nhau (hoặc `token` khác nhau) → **CẢ HAI phải hoạt động độc lập**, gọi đúng API base của chính nó,
không giẫm chân. Đo bằng cách bắt request thật (resource-timing / `read_network_requests`) xem
instance A gọi đúng origin A, instance B gọi đúng origin B — không đọc UI mà đoán, đọc network thật.

---

## C. T27-3 — cảnh báo lệch-surface, không chặn

Ca thử: mount `{convId}` trỏ vào ca `surface='full'` (có sẵn nhiều, ví dụ các ca T25-7/T26-5 cũ) →
widget PHẢI hiện dòng cảnh báo, nhưng **KHÔNG được chặn chat** (dispatch nói rõ "KHÔNG chặn"). Đối
chứng: mount ca `surface='embed'` → KHÔNG có cảnh báo này.

---

## D. Kỷ luật đo (không đổi từ các PREP trước — nhắc gọn)
- Tab mới + bài kiểm sức khoẻ tab (soát `document.hidden` trước khi quy kết wedge).
- `127.0.0.1`. Freeze soát trước VÀ sau. Tiêu chí "xong" = `tasks` hết running/pending.
- Đọc đúng tầng JSON (`response['conversation']['x']`).
- Đối chứng dương ở mọi phép đo có thể ra rỗng/0/không-thấy-gì.
- Bẫy môi trường mới nếu gặp → thêm vào memory tester ngay, đừng để lần sau vấp lại.
