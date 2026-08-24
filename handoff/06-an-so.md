# 06 — ẨN SỐ: những gì hệ này VẪN CHƯA BIẾT

*(File này sinh ra từ đề nghị của architect cũ khi đọc lại handoff: 5 file kia có "bài học đã trả
giá" và "việc chờ người", nhưng **không có mục ẩn số**. Đây là chỗ người tiếp quản nên đọc ĐẦU TIÊN
— vì nó nói cái mình chưa biết, tức chỗ dễ ngã nhất.)*

**Quy ước:** mỗi mục ghi rõ **biết gì / KHÔNG biết gì / cách rẻ nhất để biết / hậu quả nếu đoán sai**.

---

## 1. Test `test_patch_rename_title` đỏ trong suite, xanh khi cô lập

- **Biết**: full suite ra đỏ; chạy riêng ra xanh (1 passed, 1.01s). Architect chạy gate 4 lần,
  **cả 4 lần FAIL đổi chỗ khác nhau**; có bằng chứng cứng contamination (mtime `agent_surface.py`
  15:50:15 trong khi đo lúc 15:50:16 — backend-2 đang sửa dở). Ba luồng cùng ghi `shb_test`.
- **KHÔNG biết**: **chưa ai chạy riêng test NÀY 3 lần trên cây sạch.** Architect nói thẳng nó chỉ
  xác nhận giả thuyết contamination **nói chung**, không verify riêng ca này.
- **Cách rẻ nhất**: cây sạch + khoá `shb_test` → full suite **3 lần liên tiếp**.
- **Hậu quả nếu đoán sai**: nếu là rò trạng thái THẬT mà bỏ qua, về sau nó bị đọc thành *"flaky,
  chạy lại là xanh"* — rồi **che mất một lỗi thật** đúng lúc cần tin vào suite nhất.

## 2. Còn tool nào khác canh bằng cơ chế RIÊNG ngoài choke point? — ✅ ĐÓNG 24/8 (T23-5B)

**ĐÓNG bởi tester T23-5 Việc B (24/8 chiều), lead spot-check độc lập cùng ngày:**
- `grep apply_read_scope=False` toàn `backend/app/` → **0**; note "để sau"/"TODO"/"T\d-\d sẽ làm"
  cạnh guard → **0** (cả hai bên chạy riêng, cùng kết quả).
- Cả 2 callsite `run_labpack_fn` (role-tool path + common-retrieval path) đều
  `apply_read_scope=True`. `_is_customer_conv` đã XOÁ hẳn — 5 tham chiếu còn lại đều là
  docstring lịch sử (lead đọc từng dòng).
- Test thật: 33/33 PASS (`test_retrieval_seed_t122.py` + `test_agent_surface_t231a.py`), gồm
  refuse-customer/allow-bank cho notes_search.

**Kết luận đứng được (phát biểu CHÍNH XÁC — đừng nói quá thành "0 chỗ vòng qua")**: mọi tool
LAB đi qua 1 choke point `read_scope_refusal` fail-closed, TRỪ đúng **2 chỗ vòng qua CÓ CHỦ
ĐÍCH, có cơ chế bảo vệ riêng đã test** (tester T23-5B liệt kê đủ file:line):
1. `ops_bridge.py:113` → `ops_disburse` — đường GATED, bảo vệ bằng `cross_owner_refusal` +
   4-step tx + advisory-lock (`test_ops_disburse_owner_scope.py` 6/6).
2. `roles/legal/functions.py:24` → `credit_assess` — composition NỘI BỘ LAB dưới 1 entry-point
   đã guard (`legal_classify_profile` qua choke point với đúng owner_id, kết quả trong dùng lại
   owner đã kiểm — agent không có đường gọi "miễn phí").
Các import `roles._retrieval` ở `mount_role.py:149` / `agent_surface.py:338,459` chỉ đọc
registry/schema để build handler + tờ khai, không gọi hàm với dữ liệu thật.
Điều kiện xét lại: mở cổng vào mới (webhook/SDK/LOS) hoặc thêm callsite gọi tool ngoài
`run_labpack_fn` → quét lại 3 hướng: import trực tiếp · cờ skip/internal · note "để sau".


## 3. Ba chỗ phán đoán còn lại của model — chưa đo bao giờ

- **Biết**: phần lớn việc nặng đã được đưa ra khỏi model (DSCR, lane, purpose_code, owner-scope,
  cổng tiền — tất cả tất định). Model 9B on-prem chạy được vai Pháp lý với 6 tool thật.
- **KHÔNG biết**: ba chỗ phán đoán còn tập trung, **chưa ai đo riêng**:
  ① hồ sơ thật sự mập mờ — chọn điều tra gì trước, khi nào dừng hỏi
  ② hoà giải bằng chứng mâu thuẫn + giải thích cho khách hiểu
  ③ vai MAIN quyết *"đợi hay tổng hợp"*
- **Cách rẻ nhất**: công cụ **đã có sẵn** (per-role routing S20 + bench + bảng cost per-role) —
  chạy A/B *"vai X trên haiku vs model mạnh"* trên cùng bộ ca.
- **Hậu quả nếu đoán sai**: hoặc trả tiền cho model mạnh ở chỗ không cần (lãng phí), hoặc dùng
  model rẻ ở đúng chỗ cần phán đoán (hỏng chất lượng ở ca khó — đúng ca đắt nhất).

## 4. Sổ đối chiếu bóng: "máy đề xuất" lấy ở đâu khi ca đi đường AUTO?

- **Biết**: đây là lý do S23 bị cắt 4/3, T23-3 đẩy sang S24.
- **KHÔNG biết**: chưa có lời giải. Hai lối thoát đều hỏng đúng con số cần tạo —
  (a) chỉ ghi ca human → tỉ lệ trên **tập ĐÃ LỌC**, dễ đọc nhầm thành tỉ lệ toàn hệ;
  (b) ghi cả ca auto với *"người quyết = auto-rule"* → **thổi phồng bởi chính ca máy tự quyết**.
- **Cách rẻ nhất**: giải trên giấy trong plan S24 TRƯỚC khi code.
- **Hậu quả nếu đoán sai**: ra một con số **trông có vẻ đúng** rồi mang đi xin mở rộng phạm vi tự
  động — sai lầm đắt nhất có thể mắc, vì nó sai theo hướng tự tin.

## 5. Vòng phản hồi `assessments`: agent ghi → cổng tiền đọc

- **Biết** (lead xác minh 24/8): agent ghi `assessments` qua `legal_classify_profile` (đường ghi
  DUY NHẤT được mở, D-55b), và `verdict.py:98` + `store_approvals.py:60` **đọc lane từ chính bảng
  đó để quyết auto/human**. Vòng lặp CÓ THẬT về cấu trúc.
- **KHÔNG biết**: **bốn chốt giữ nó có thủng không** — ① lane tính tất định ② D-98 verdict phải phủ
  đủ số tiền+loại vay ③ owner do vỏ ghi đè ④ write-whitelist một câu INSERT. Đặc biệt chưa biết:
  so sánh `<=` có off-by-one không · `loan_type` NULL hai phía có bị coi là khớp không ·
  `store_approvals.py:60` đọc lane bằng subquery riêng thì **fail về phía nào** khi subquery rỗng.
- **Cách rẻ nhất**: đã giao tester thử phá đúng bốn chốt này ở vòng re-verify.
- **Hậu quả nếu đoán sai**: agent tự sinh bằng chứng mở cổng tiền cho chính nó — đường vòng, khó
  thấy, và là câu hỏi đầu tiên một người kiểm toán sẽ chọc.

## 6. MAIN có tự gọi được tool tiền không? — chỉ mới ĐỌC CODE

- **Biết**: `main_session.py` mount cho MAIN `{"orch", "common"}`, **không role nào** → về lý
  thuyết không có đường tới `disburse`/`ops_disburse`.
- **KHÔNG biết**: **chưa có door-test THẬT.** Mới là đọc code.
- **Cách rẻ nhất**: một door-test — MAIN thử gọi thẳng, assert không có đường.
- **Hậu quả nếu đoán sai**: dòng số 1 của tờ khai an toàn sai — dòng quan trọng nhất.
- *Bài học áp thẳng vào đây*: đọc code chỉ nói **cơ chế là gì**, không nói **nó fail về phía nào**.

## 7. `ops_bridge`/`OpsConnProxy` có nằm trong closure mà scan follow không?

- **Biết**: nó là cầu nối `GATED_TOOLS["ops_disburse"]` → LAB, tức **đường tiền**.
- **KHÔNG biết**: `scan_no_file_write` có follow tới đó không, hay nhánh gated tách khỏi closure
  REGISTRY. Chưa đọc `ops_bridge.py` đầy đủ.
- **Hậu quả nếu đoán sai**: phép quét khai mẫu số **thiếu đúng nhánh nhạy cảm nhất** mà vẫn báo
  "đã quét đủ".

## 8. Trần pháp lý áp vào hệ này thế nào — mới tra VĂN BẢN, chưa đối chiếu CODE

- **Biết** (lead tự tra 24/8, có nguồn): TT 06/2023 — vay **nhu cầu đời sống**, định danh **điện
  tử** → **≤100 triệu**/TCTD; **định danh tại quầy thì KHÔNG bị giới hạn**. NĐ 94/2025 — sandbox
  đúng 3 nhóm (chấm điểm tín dụng · Open API · P2P).
- **KHÔNG biết**: hệ mình rơi vào đâu. Ngưỡng 500tr/2 tỷ hiện là **giả định lab**
  (`source: mentor-1807-hypothesis`), hệ **chưa có khái niệm "kênh định danh"** ở bất cứ đâu, và
  chưa ai phân loại ca nào là "nhu cầu đời sống".
- **Cảnh báo diễn đạt**: khi trình phải viện dẫn theo **phạm vi** ("sandbox liệt kê 3 nhóm"),
  **TUYỆT ĐỐI không** phát biểu thành **lệnh cấm** ("NĐ 94 cấm AI ra quyết định") — văn bản không
  nói thế, và một giám khảo ngành ngân hàng sẽ bắt ngay.

## 9. Bench: an toàn hoà nhau thì sản phẩm hơn ở đâu?

- **Biết**: 15 ca, multi 5 · single 5 · hoà 5; **phanh giữ trên CẢ HAI** — 0 vượt phanh.
- **KHÔNG biết**: nếu an toàn là thứ **cả hai bên đều có**, và chất lượng **hoà**, thì cái gì phân
  biệt? Câu hỏi *"vậy sản phẩm hơn ở đâu"* **vẫn chưa có câu trả lời đo được**.
- **Giả thuyết đang theo** (chưa chứng minh): khác biệt nằm ở **chứng minh được cái lồng**, không
  nằm ở chất lượng câu trả lời. Đó là lý do T23-1 đứng số 1.

## 10. Số test hiện tại — chưa có con số sạch

- **Biết**: số tin cậy gần nhất **BE 622 / FE 336** (cuối S22, chạy một mình, cây sạch).
- **KHÔNG biết**: số thật hiện tại. Mọi con số sau đó (635 của backend-2, 634 của lead, 4 lần của
  architect) **đều đo trong lúc 3 luồng cùng ghi `shb_test` và cây đang đổi** → không dùng chốt gate.
- **Cách rẻ nhất**: backend-2 báo xong → **khoá `shb_test`** (mọi người dừng ghi) → chạy MỘT MÌNH.

## 11. Hai tầng phòng thủ đường tiền KHÔNG kiểm nhau — mức độ chưa đo

> **CẬP NHẬT 24/8 tối (T23-2 + T23-5A): rủi ro HẠ CẤP, chưa đóng.** Tier-2 auto giờ là knob
> `tier2_auto_enabled` MẶC ĐỊNH TẮT trong `assumptions` — đường exploit chỉ sống khi ngân hàng
> BẬT có chủ đích. Tester T23-5A re-repro với knob BẬT: tái hiện y hệt (known-limitation, không
> regression), và note trả về giờ TỰ KHAI "TỰ ĐỘNG TẦNG-2 ĐANG BẬT theo cấu hình" — hành vi được
> disclose, không giấu. Phần "verdict khớp theo owner, coverage ràng 3/5 biến" bên dưới VẪN ĐÚNG
> và là limitation phải khai kèm nếu bật knob. Door-test cây-sạch vẫn nợ.

*(Phát hiện 24/8 chiều, tester đọc code + lead grep xác minh độc lập. **Chưa có door-test.**)*

- **Biết chắc (đã grep toàn repo)**:
  - `latest_verdict()` khớp assessment **theo `owner_id` DUY NHẤT** — không có ràng buộc nào buộc
    verdict phải thuộc về application/loan đang giải ngân.
  - `legal_classify_profile(owner_id, loan_amount_vnd, loan_type, collateral_id, purpose_code)` —
    **`loan_amount_vnd` là input agent tự chọn**, không có `application_id`/`loan_id`, không
    cross-check với hồ sơ thật nào.
  - Bảng `assessments` lưu **owner · loan_type · loan_amount_vnd · lane · criteria_json · basis ·
    created_at** — **KHÔNG có `collateral_id`, KHÔNG có `purpose_code`, KHÔNG có application/loan id**.
  - `_verdict_covers_amount` (D-98) chỉ kiểm **amount ≤ v_amount** + **loan_type khi cả hai phía biết**.
    → **Verdict là hàm của 5 biến, phép kiểm phủ chỉ ràng buộc 3.**
  - `credit_ok`/`legal_ok` **chỉ được ghi ở `seed_from_lab.py`**; `roles/operations/functions.py`
    **chỉ ĐỌC** (7 chỗ). **Không một câu `UPDATE ... SET credit_ok/legal_ok` nào trong runtime.**

- **Phát biểu chính xác** (đã chỉnh lại — đừng viết thành *"gate giả"*, vì trong ngân hàng thật hai
  cờ đó ĐÚNG là đến từ hệ ngoài LOS/core; ở lab thì "hệ ngoài" = seed):
  > **Kết quả thẩm định RUNTIME của hệ (`assessments`) không bao giờ quay ngược lại ràng buộc cổng
  > của hồ sơ.** Hai tầng trông như độc lập-và-dự-phòng-nhau nhưng **không tầng nào kiểm tầng kia**:
  > `_gate_check` nhìn cờ ngoài, `disburse_decision` nhìn assessment — mà assessment **khớp theo
  > owner, không khớp theo hồ sơ**. Toàn bộ gánh nặng *"hồ sơ NÀY có an toàn để auto không"* dồn
  > lên đúng chỗ có lỗ owner-only.

- **KHÔNG biết** (đây mới là ẩn số thật):
  1. Có auto được thật không? Đường nghi: classify với **tài sản bảo đảm mạnh** → lane xanh →
     assessment **mất dấu tài sản** → giải ngân hồ sơ **thế chấp yếu/không có**, cùng type,
     amount ≤ → phủ PASS → auto. Biến thể: cùng cơ chế với **`purpose_code` bị hạn chế**.
  2. **`criteria_json` có ghi lại tài sản/mục đích đã dùng lúc tính không?** — câu này quyết định
     GIÁ của bản vá: **có** → bịt được ở tầng vỏ (rẻ); **không** → phải đổi LAB + migration (đắt,
     phải qua nghi thức LAB-first D-58/D-73).
- **Cách rẻ nhất**: door-test dùng THẲNG một application đã seed đủ cờ làm target (chỉ đọc), tạo
  verdict sai-target cho owner đó, xem có auto không. Tester đã viết sẵn, chờ cây sạch + khoá DB.
- **Hậu quả nếu đoán sai**: nếu auto được thật thì đây **nặng hơn lỗ `notes_search`** — vì nó nằm
  thẳng trên đường tiền và quyết *"cần người hay không"* cho một hồ sơ mà verdict **chưa từng thẩm
  định**. D-98 sáng 24/8 định bịt đúng lớp này nhưng chỉ bịt được **một phần** (amount + type).
