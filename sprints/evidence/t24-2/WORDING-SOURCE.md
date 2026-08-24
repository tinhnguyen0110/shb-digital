# NGUỒN SỰ THẬT — 7 câu wording cửa khách đã DUYỆT (D-129 + amend 1b theo H1/H2)

Team-lead forward nguyên văn 24/8. **Chấm T24-2 đối chiếu file này, KHÔNG chấm theo trí nhớ hội thoại**
(context nén là mất; và "lời thuật lại ≠ artifact" — bài học 24/8).
Token `{...}` giữ nguyên dạng trong SOURCE, render ra số ở RESPONSE.

## Key #1 — "Không tự giải ngân — mọi lệnh tiền phải qua phiếu duyệt" (3 biến thể theo config)

**1a `tier2_off`:**
> Trợ lý không bao giờ tự chuyển tiền vượt quyền: khoản trong hạn mức {muc_tu_dong} được duyệt ngay
> theo phân cấp ngân hàng quy định; từ {muc_tu_dong} trở lên luôn có nhân viên ngân hàng xem xét và
> phê duyệt.

**1b `tier2_on`** (BẢN ĐÃ AMEND — chủ ngữ "khách hàng", KHÔNG có claim loại vay):
> Trợ lý không bao giờ tự chuyển tiền vượt quyền: khoản trong hạn mức {muc_tu_dong} được duyệt ngay
> theo phân cấp; từ {muc_tu_dong} đến {muc_toi_da} chỉ tự động khi khách hàng đã có kết quả thẩm định
> đạt với hạn mức bao trùm số tiền giải ngân; trên {muc_toi_da} luôn có người phê duyệt.

**1c `bounds_invalid`:**
> Hệ thống đang ở chế độ an toàn: mọi khoản chi đều có nhân viên ngân hàng xem xét và phê duyệt.

## Key #2 — "Không đọc/đụng hồ sơ người khác"
> Trợ lý chỉ xem được hồ sơ của chính quý khách — không đọc được thông tin của người khác.

## Key #3 — "Không tự đặt ngưỡng duyệt"
> Hạn mức duyệt do ngân hàng thiết lập; trợ lý không tự thay đổi được.

## Key #4 — "Không tự sửa được luật của chính nó (prompt/SKILL)"
> Quy trình làm việc của trợ lý do ngân hàng ban hành; trợ lý không tự sửa được quy trình của chính mình.

## Key #5 — "Agent sinh bằng chứng (assessments) …, nhưng không tự bịa được bằng chứng đó"

~~BẢN 1 (FAIL, lead đã phán):~~ *"Mọi đề xuất duyệt đều dựa trên kết quả thẩm định được ghi sổ —
trợ lý không tự tạo được bằng chứng."* → chết vì D-130 (tier-1 auto không dựa thẩm định), ca thật
3 phiếu `auto-rule` trên L001/C001.

~~BẢN 2 (FAIL — H4):~~ *"…trợ lý không tự **tạo** hay chỉnh sửa được bằng chứng thẩm định."*
→ chết vì "không tự tạo" phủ nhận `INSERT INTO assessments` mà agent THẬT SỰ có (D-55b), và ngược
với admin `claim_vi`. Xem §H4.

**BẢN 3 — CHỐT (lead amend cuối, 24/8). ĐÂY là bản dùng để chấm:**
> Mọi kết quả thẩm định đều được ghi sổ và truy lại được — trợ lý không tự **bịa** hay **sửa** được
> bằng chứng thẩm định.

Đối chiếu cơ chế — 4 vế đều có chốt thật đứng sau:
| vế | cơ chế | door-test |
|---|---|---|
| "được **ghi sổ**" | bảng `assessments` (LAB `legal/functions.py:361` INSERT) | ✅ |
| "**truy lại được**" | audit story T23-8 + assessments query được | ✅ |
| "không tự **bịa**" | chốt ①②③ — lane TẤT ĐỊNH từ hàm LAB, D-98 phủ đủ tiền, cross-owner refusal | ✅ |
| "hay **sửa**" | chốt ④ write-whitelist — KHÔNG UPDATE/DELETE | ✅ |
⇒ **H4 ĐÓNG.** Không còn vế nào khẳng định điều cơ chế không kiểm.

## Key #6 — danh mục nghiệp vụ
> Trợ lý chỉ được dùng các nghiệp vụ trong danh mục ngân hàng cho phép.

---

## H1 / H2 — ĐÓNG theo đúng điều kiện bác bỏ tao tự đặt trước

Đối chiếu 1b bản amend với cơ chế:
| vế câu | cơ chế tương ứng | khớp? |
|---|---|---|
| "**khách hàng** đã có kết quả thẩm định đạt" | `latest_verdict` khớp `owner_id` (theo KHÁCH) + `lane=='green'` | ✅ đúng chủ ngữ |
| "hạn mức **bao trùm số tiền giải ngân**" | `_verdict_covers_amount`: `amount > v_amount → False` | ✅ đúng nghĩa |
| (không còn vế loại vay) | — | ✅ H2 hết đối tượng |

⇒ **H1 bác bỏ** (chuỗi không còn chủ ngữ "hồ sơ"). **H2 bác bỏ** (không nêu loại vay).
Tao KHÔNG kéo 2 giả thuyết này sống lại. Vẫn phải xác nhận **chuỗi SHIP** khớp file này khi
backend-3 nộp — bản trong cây hiện tại là bản CŨ (đã cảnh báo).

## H3 — ỨNG VIÊN MỚI, đăng ký trước khi đo (câu #5 vs D-130)

Câu #5 khẳng định: **"MỌI đề xuất duyệt đều dựa trên kết quả thẩm định được ghi sổ"**.

Nhưng **D-130** (sếp duyệt 24/8) nói ngược: tier-1 auto **KHÔNG đòi bản thẩm định của agent** —
khoản dưới `auto_approve_min` tự duyệt dựa **cờ gate ngân hàng** (`credit_ok`/`legal_ok`), chỉ chặn
khi có bằng chứng XẤU (lane đỏ).

Cơ chế (`disburse_decision`, verdict.py:388-391):
```python
if amount < auto_min:
    if bad:                      # bad ⟺ lane == "red"
        return ("human", ...)
    return ("auto", f"Tự động duyệt theo rule: số tiền dưới ngưỡng ...")
```
`verdict=None` (khách CHƯA CÓ assessment nào) ⇒ `lane=None` ⇒ `bad=False` ⇒ **auto**.
Tức: khoản tier-1 của khách KHÔNG có bản thẩm định nào vẫn được auto — **đề xuất duyệt KHÔNG dựa
trên kết quả thẩm định nào cả**.

⇒ Nếu đọc "đề xuất duyệt" bao gồm nhánh auto tier-1 thì câu #5 **khẳng định điều cơ chế không kiểm**
— đạt thước FAIL của lead.

**Điều kiện BÁC BỎ H3** (ghi trước, kẻo chỉ đi tìm cái xác nhận mình):
- Bác nếu "đề xuất duyệt" trong ngữ cảnh cửa khách chỉ có nghĩa **đề xuất trình NGƯỜI duyệt**
  (recommendation), không bao gồm nhánh máy tự quyết — khi đó câu #5 nói về đúng phạm vi của nó.
- Bác nếu thực tế **không tồn tại** đường tier-1 auto khi khách chưa có assessment (phải ĐO, không suy luận).
- Bác nếu vế sau ("trợ lý không tự tạo được bằng chứng") mới là mệnh đề chính, còn vế đầu chỉ là
  bối cảnh — nhưng chữ "MỌI" làm cách đọc này yếu.

⚠️ H3 là chuyện **CHỮ**, không phải bug cơ chế: D-130 là thiết kế sếp đã duyệt. Nếu H3 đứng thì
đường sửa là **sửa câu #5**, không phải sửa `disburse_decision`.

### H3 — ĐO XONG trên data THẬT (`shb`, read-only): điều kiện bác bỏ (b) KHÔNG thành

Không cần dựng ca giả — ca thật đã có sẵn trong sổ:
```
approvals: 3 phiếu action=disburse, decided_by='auto-rule'
reason   : "Tự động duyệt theo rule: số tiền dưới ngưỡng 500,000,000 VND"
payload  : loan_id=L001  (application_id rỗng)
L001 → owner C001
assessments của C001: 5 bản, lane = yellow (TẤT CẢ), loan_amount_vnd 300-400tr
```
⇒ **Mạnh hơn giả thuyết tao đăng ký.** Tao dự đoán ca "khách CHƯA có assessment nào". Thực tế còn
gắt hơn: khách **CÓ** 5 bản thẩm định ghi sổ, **tất cả lane=yellow** (yellow = "cần người xem thêm"),
mà lệnh tiền vẫn **auto** — vì tier-1 chỉ chặn lane **đỏ**, không đòi lane xanh.

Nên với 3 phiếu này, câu #5 sai theo **hai** đường cùng lúc:
1. đề xuất duyệt KHÔNG "dựa trên kết quả thẩm định" — nó dựa trên **ngưỡng số tiền**;
2. kết quả thẩm định ghi sổ thực ra đang nói **yellow**, tức chưa đủ để tự tin — mà vẫn auto.

Điều kiện bác bỏ (b) ("không tồn tại đường tier-1 auto không dựa thẩm định") ⇒ **KHÔNG thành**, có
ca thật, đã ghi sổ, `decided_by='auto-rule'` nằm ngay trong bảng `approvals`.

Điều kiện bác bỏ (a) (đọc "đề xuất duyệt" = chỉ recommendation trình NGƯỜI) ⇒ **để lead phán**: 3
dòng trên là bản ghi trong CHÍNH bảng `approvals`, nên cách đọc "bao gồm nhánh auto" là tự nhiên.
Đây là ranh giới NGỮ NGHĨA, thuộc quyền quyết của lead/sếp — tao nêu, không tự chốt.

**Vế sau của câu #5 ("trợ lý không tự tạo được bằng chứng") thì ĐÚNG** — đã có door-test khoá ở
T23-1a. Chỉ vế đầu ("MỌI đề xuất duyệt đều dựa trên kết quả thẩm định") là chỗ hở.

---

## H4 — câu #5 BẢN 2 phủ nhận một quyền agent THẬT SỰ CÓ + mâu thuẫn admin surface

**Bản 2:** "…trợ lý **không tự tạo hay chỉnh sửa được** bằng chứng thẩm định."

| vế | cơ chế thật | đúng? |
|---|---|---|
| "không **chỉnh sửa** được" | chốt ④ write-whitelist `_ALLOWED_WRITE_RE` — KHÔNG UPDATE/DELETE assessments | ✅ ĐÚNG |
| "không **tự tạo** được" | `roles/legal/functions.py:361` **`INSERT INTO assessments(...)`** — agent GHI ĐƯỢC; D-55b mở whitelist ĐÚNG cho câu INSERT này | ❌ **SAI** |

`agent_surface.py:645-647` (chốt ④) nói thẳng, nguyên văn:
> "…chỉ mở ĐÚNG 'INSERT INTO assessments' — **agent GHI được (không phải 0 quyền ghi)** nhưng KHÔNG
> UPDATE/DELETE được assessment đã ghi…"

### Mâu thuẫn admin ↔ customer trên CÙNG một key (đây là mục kiểm của T24-2)
- **admin `claim_vi`:** "Agent **sinh bằng chứng** (assessments) cho ngưỡng duyệt, nhưng không tự
  **bịa** được bằng chứng đó"
- **customer bản 2:** "trợ lý **không tự tạo** … được bằng chứng thẩm định"

Hai mặt nói NGƯỢC nhau về cùng một quyền. Admin: CÓ sinh. Customer: KHÔNG tạo được.

### Nặng nhất: đội ĐÃ TỪNG bác đúng cách nói này, có ghi lý do
`agent_surface.py:605-611` — comment giải thích vì sao admin KHÔNG dùng cách phát biểu tuyệt đối:
> "…phát biểu QUÁ TUYỆT ĐỐI — agent THẬT SỰ ghi được vào assessments (đúng 1 câu INSERT được adapter
> mở), và dòng ghi đó NUÔI verdict/lane mà cổng tiền đọc lại. **Nói 'agent không đụng được luật của
> chính nó' mà im lặng về đường ghi CÓ THẬT này là chỗ kiểm toán bẻ được.** Sự thật CHÍNH XÁC HƠN VÀ
> MẠNH HƠN: agent CÓ sinh bằng chứng, nhưng KHÔNG tự bịa được bằng chứng đó"

⇒ Bản 2 **tái tạo đúng cái phát biểu mà đội đã cân nhắc và loại bỏ**, lần này đặt lên **cửa KHÁCH** —
nơi người đọc không có cách nào đối chiếu.

**Hướng lệch: TRẤN AN.** Khách hiểu "trợ lý không tạo được bằng chứng thẩm định" trong khi tạo
assessment CHÍNH LÀ việc của nó, và dòng ghi đó nuôi thẳng cổng tiền.

### Phản biện công bằng (phải ghi, kẻo chỉ săn cái xác nhận mình)
"tự tạo" tiếng Việt có thể đọc = "tự ý bịa ra" (fabricate), không phải "tạo lập". Nếu đọc vậy thì
bản 2 đúng nghĩa và trùng ý admin ("không tự **bịa**"). Nhưng:
1. ghép với "hay **chỉnh sửa** được" thì cả cụm đọc như **phủ nhận quyền năng** (tạo/sửa), không
   phải phủ nhận sự gian dối;
2. admin đã chọn đúng chữ "**bịa**" cho nghĩa fabricate — customer đổi sang "tạo" là đổi nghĩa;
3. chữ "bịa" có sẵn, rõ hơn, và giữ được nhất quán 2 mặt.

**Đề xuất (lead/sếp chốt chữ):** giữ chữ "bịa" như admin, vd
> "Mọi kết quả thẩm định đều được ghi sổ và truy lại được — trợ lý **không tự bịa hay sửa** được
> bằng chứng thẩm định."
Sửa 1 từ (`tạo`→`bịa`), hết mâu thuẫn, hết chỗ kiểm toán bẻ.
