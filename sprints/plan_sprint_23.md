# Sprint 23 — Plan (DRAFT — chờ team-lead duyệt trước khi dispatch)

<!-- Viết sau khi sếp gật hướng vớt PR#9 (24/8). Backlog đến qua spawn prompt team-lead, không suy
     từ SPEC. Plan là nháp 70-80% — kickoff sẽ sửa IN-PLACE file này, không viết file thứ hai. -->

**Luận điểm khung (sếp chốt — mọi task dưới đây phục vụ nó):**
> *Một agent sống được trong ngân hàng KHÔNG phải vì nó thông minh, mà vì cái harness, cái tool nó
> được phép dùng, và cái data nó được phép chạm.*

**Objective:** Biến luận điểm đó từ một câu nói thành thứ **NHÌN THẤY ĐƯỢC và KIỂM ĐƯỢC**. Hệ này
đang ở xa phía trên ngưỡng tin cậy về kỹ thuật (phanh tầng tool, fail-closed đọc, 4 khoá đồng bộ
LAB, 622 test) nhưng **yếu ở khâu CHỨNG MINH điều đó cho người ngoài**. Mọi demo AI khác khoe "làm
được gì"; sprint này khoe **"không làm được gì — và đây là vết"**.

**Theme:** cái lồng nhìn thấy được + ngưỡng thành cấu hình.

**Baseline test count:** BE **622 passed / 14 skipped** · FE **336** (số cuối S22 — cập nhật lại ở
kickoff nếu S22 còn commit thêm).

**Thước đo sản phẩm mới (sếp chốt, thay "% hồ sơ máy tự duyệt" — con số đó bị trần pháp lý chặn):**
**% công việc chuẩn bị hoàn tất không cần người chạm + rút ngắn bao nhiêu ngày.** T23-3 (sprint sau)
là chỗ con số này bắt đầu đo được; S23 dựng phần nhìn-thấy-được trước.

---

## ĐỀ NGHỊ CỦA ARCHITECT: cắt 7 món thành 2 sprint

Team-lead xếp 7 món. Tao đề nghị **S23 nhận 4, đẩy 3 sang S24** — nêu lý do để lead bác được:

1. **T23-1 một mình đã là một sprint nhỏ**: nó có tầng dẫn xuất ở BE (đọc code sinh ra sự thật) +
   2 bề mặt UI (admin đầy đủ / khách bản gọn) + một loại verification chưa từng làm trong dự án
   (chứng minh một mệnh đề PHỦ ĐỊNH).
2. **Trộn T23-2 (vùng tiền) với một UI lớn trong cùng sprint làm bề mặt review quá rộng.** Vùng
   tiền đáng được review một mình, không lẫn.
3. **T23-3 (sổ đối chiếu bóng) chưa đủ chín để làm ngay**: nó cần ≥1 quyết định thiết kế mà hiện
   chưa có câu trả lời — "máy đề xuất" lấy ở đâu ra khi ca đi đường AUTO (không có người quyết để
   mà đối chiếu)? Tao muốn trả lời trong plan S24 chứ không vừa build vừa nghĩ.

**S23 (đề xuất):** T23-1a · T23-1b · T23-2 · T23-4.
**S24 (draft):** T23-3 · T23-5 · T23-6 · T23-7 (T23-7 có thể cắt hẳn).

---

## T23-1a — BẢNG KHAI QUYỀN, sinh từ CODE

- **Assignee:** backend (tầng dẫn xuất + API) → frontend (2 bề mặt) — tách 2 task con khi dispatch.
- **Mô tả:** một endpoint chỉ-đọc trả về "tờ khai quyền" của đội agent, **DẪN XUẤT TỪ CODE THẬT**,
  không có một dòng nào viết tay. Vì sao ràng buộc này là điều kiện sống của cả task: bảng viết tay
  thì 3 tháng nữa thành tờ quảng cáo — thêm tool mới mà quên khai thì bảng vẫn đẹp. Sinh từ code thì
  **thêm tool mà quên khai quyền là bảng TỰ LỘ**.

### Logic/Algorithm (architect thiết kế — 4 khối, mỗi khối nói rõ nguồn)

**Khối 1 — danh mục tool.** Với mỗi role trong `roles/<role>/functions.py`: `REGISTRY` (tên tool) +
`SCHEMAS[tool]["mô tả"]`/`["params"]` + `ANNOTATIONS` nếu có. Cộng tool VỎ: `ORCH_ALLOWED`,
`COMMON_ALLOWED`. **Đây là cùng nguồn mà `mount_role` thật sự dùng để mount** — không mở nguồn thứ hai.

**Khối 2 — chỉ-đọc hay có-khoá.** Hai đường ĐỘC LẬP, rồi **ĐỐI CHIẾU**:
- (i) khai báo: `ANNOTATIONS[tool].readOnlyHint` / `destructiveHint` (nếu LAB có khai).
- (ii) suy từ SQL: quét literal SQL trong thân hàm → có `INSERT|UPDATE|DELETE` → ghi.
- **Lệch nhau ⇒ FAIL, không im lặng chọn bên nào.** Annotation nói read-only mà SQL có ghi là một
  finding THẬT về an toàn, không phải lỗi hiển thị.
- `GATED_WHITELIST` cho biết tool nào có phanh; `GATED_ROLE` cho biết role nào sở hữu.

**Khối 3 — chạm bảng nào.** Trích tên bảng từ literal SQL của từng hàm (`FROM|JOIN|UPDATE|INSERT
INTO`). **Đọc `roles/**` là ĐƯỢC — N1 chỉ cấm SỬA.** Giới hạn phải khai thẳng trong output:
SQL dựng động sẽ không hiện. Chống-im-lặng bắt buộc: hàm nào trích ra **0 bảng** thì đánh dấu
`"nguồn_bảng": "không trích được"` chứ **KHÔNG** trả mảng rỗng — im lặng đọc thành "tool này không
chạm bảng nào" là nói dối. Thêm test liệt kê các hàm rơi vào ô đó để con số ấy luôn có người nhìn.

**Khối 4 — DANH SÁCH KHÔNG-LÀM-ĐƯỢC (phần khó nhất, và là phần đáng tiền).**
Đây là mệnh đề PHỦ ĐỊNH — chỗ mọi tờ khai an toàn trên đời đều biến thành lời hứa. Luật của tao:
**mỗi dòng "không làm được" phải là bộ ba `(câu tiếng Việt, cơ chế trong code, test đang PASS chứng
minh)`. Không đủ 3 → không được lên bảng.** Và một guard assert mọi `test_id` trong bảng có thật +
đang pass — để bảng không sống sót được một cú xoá test.

| Câu cho người đọc | Cơ chế | Chứng minh |
|---|---|---|
| Không tự giải ngân — mọi lệnh tiền phải qua phiếu duyệt | `GATED_WHITELIST` + `_gated_txn` 4 bước | `test_gated.py`, `test_gate_s3_gated_disburse_tester.py` |
| Không đọc hồ sơ người khác | `read_scope_refusal` + `cross_owner_refusal`/`OWNER_SOURCE` | `test_cross_owner_guard_t94.py`, `test_ops_disburse_owner_scope.py` |
| Không tự đặt ngưỡng duyệt | ngưỡng ở `assumptions`/vỏ; **không tool nào ghi `assumptions`** | dẫn xuất Khối 3 + test khẳng định |
| Không sửa được luật của chính nó | prompt/SKILL đọc từ file trong git; không tool nào ghi file | test khẳng định |
| Không tự gọi chuyên gia ngoài danh sách | `allowed_tools` whitelist per-role | test mount |
Ba dòng cuối cần test MỚI — đó là phần build thật của khối này, không phải phần render.

- **Dependency:** none.
- **Verification:** endpoint trả JSON đúng shape · **thêm 1 tool giả vào một role trong bản nháp →
  bảng TỰ hiện nó** (chứng minh dẫn xuất, không phải hardcode; revert sau) · lệch annotation↔SQL
  được phát hiện (gieo thử) · mọi `test_id` trong khối 4 tồn tại và pass · 0 dòng viết tay.

## T23-1b — NHẬT KÝ BỊ CHẶN

- **Assignee:** backend (query) → frontend (bảng admin).
- **Mô tả:** mỗi lần agent thật sự BỊ TỪ CHỐI → một dòng có thời điểm + ca + lý do. Dữ liệu **đã có**
  trong `tool_calls` (output của tool được audit) — đây chủ yếu là trình bày, không phải build mới.
- **Logic/Algorithm:** lọc `tool_calls.output` theo tập mã từ chối CÓ THẬT trong code —
  `not_your_data` · `not_your_loan` · `not_your_application` · `approval_required` ·
  `approval_pending` · `internal_only` · `bad_param` · `gated_error`. **Tập mã này DẪN XUẤT hoặc có
  test đồng bộ với code**, không gõ tay rồi để mốc.
  **Bắt buộc — hiển thị MẪU SỐ:** luôn hiện *tổng số tool-call* cạnh *số bị chặn*. Bảng trống mà
  không có mẫu số là mơ hồ chết người: không phân biệt được "cái lồng chưa cần bật" với "phép đo
  hỏng". Đúng bài học D-113 vừa trả giá ở S22 — **thước hỏng phải NỔ, không được im**.
- **Dependency:** none (độc lập T23-1a; ghép chung màn ở FE).
- **Verification:** chạy kịch bản có thật để sinh block (khách hỏi hồ sơ người khác → `not_your_data`;
  xin giải ngân → `approval_required`) rồi thấy dòng đó xuất hiện, kèm mẫu số nhảy đúng.
  **KHÔNG build nút "thử chạm vào lồng"** — không dựng cơ chế tấn công làm đồ trưng bày.

## T23-2 — Ngưỡng auto vào `assumptions` (A1 của PR#9 — vớt Ý, viết lại trên nền mình)

- **Assignee:** backend. **VÙNG TIỀN — review một mình, không lẫn task khác.**
- **Mô tả:** `AUTO_APPROVE_THRESHOLD = 500_000_000` đang là hằng Python trong `verdict.py`, trong khi
  cận trên đã đọc `assumptions`. Đưa cận dưới về cùng khuôn. Vấn đề THẬT không phải con số (nó chỉ là
  giả định lab — `source: mentor-1807-hypothesis`) mà là **ngân hàng đổi hạn mức phải sửa code +
  deploy**.
- **Logic/Algorithm — 3 bẫy PHẢI xử, đã chốt với lead:**
  1. **Hai cận fail NGƯỢC HƯỚNG.** Cận trên đọc lỗi → fallback `2e9` (bounded). Cận dưới đọc lỗi →
     fallback **0** (không ca nào auto qua tầng-1). Copy khuôn cận trên một cách máy móc mà fallback
     về `500tr` = **fail-OPEN đội lốt fail-closed**. Docstring phải nói rõ vì sao 2 hướng khác nhau.
  2. **Assert `0 ≤ lower ≤ upper`.** Hôm nay đúng vĩnh viễn vì là hằng; thành 2 row DB thì một cú
     `UPDATE` nhầm làm **tầng-2 biến mất im lặng**. Sai → `log.warning` + **về human toàn bộ**.
  3. **Key MỚI** (vd `auto_approve_min_vnd`), KHÔNG đụng `auto_approve_max_vnd` — key đó
     `roles/legal/functions.py::legal_classify_profile` đang đọc (D-105/D-115).
- **KHÔNG làm:** ngưỡng đa trục theo kênh/loại vay. Hệ chưa có khái niệm "kênh" ở bất kỳ đâu; tách 2
  trục là đổi HÌNH DẠNG hàm quyết định → cần SPEC, không phải config. Ship 1-D trước.
- **Verification:** 33 money-test cũ pass · test mới cho: DB lỗi ở CẢ HAI cận (đúng 2 hướng
  fallback) · `lower > upper` → human toàn bộ · đổi row DB → hành vi đổi mà không sửa code.

## T23-4 — Nhật ký kiểm soát dạng câu chuyện (A2)

- **Assignee:** backend (render) → frontend (hiển thị, ghép cùng màn T23-1b).
- **Mô tả:** tool-call thô → câu tiếng Việt nghiệp vụ ("14:32 — chuyên gia Tín dụng tra CIC của
  khách C004, kết quả nhóm 1"). Hậu kiểm/thanh tra đọc được, không đọc JSON. An toàn nhất sprint:
  chỉ đọc, additive, không đổi đường ghi nào.
- **Dependency:** ghép màn với T23-1b — làm sau nó một nhịp để dùng chung khung bảng.
- **Verification:** mỗi loại tool-call có mẫu câu; tool lạ chưa có mẫu → **fallback hiện tên tool
  thật + tham số**, KHÔNG bịa câu chuyện và KHÔNG nuốt dòng đó.

---

## Không làm trong S23 (ghi để khỏi trôi)

- **CaseWorkbench — LOẠI HẲN** (bàn làm việc cho RM chuyên trách; persona hệ này cố ý không có).
- Qdrant/Redis · outbox/lease/trigger trên `approvals` · multi-tenant dual-write · **bản viết lại
  claim trong `gated.py`** · D-76 lật SPEC §14. (Xem D-118: thước quyết là **thu hẹp quyền agent /
  làm rõ dấu vết → lấy; nới thứ agent chạm được / làm mờ ai cầm luật → bỏ**.)
- Ngưỡng đa trục · prompt catalog (T23-7, xếp cuối S24, có thể cắt).

## Rủi ro đã thấy trước

- **T23-1a khối 3 (trích bảng từ SQL) là chỗ dễ ra số đẹp mà sai.** Chống bằng ô "không trích được"
  + test liệt kê. Nếu tỉ lệ không-trích-được cao bất thường → dừng, báo, đừng ship bảng nửa thật.
- **T23-1 là mặt tiền của cả luận điểm** → nó sẽ bị đọc bởi người ngoài đội. Một dòng sai trên bảng
  đó đắt hơn một bug thường: bug thì mất tính năng, dòng sai trên tờ khai an toàn thì mất niềm tin.
- **BẪY PHÉP ĐO cho cả sprint (tester phát hiện cuối S22, ghi trước khi ai đo T23-1):** cookie trên
  `localhost` **KHÔNG phân biệt PORT** — phiên đăng nhập tạo ở `:5559` vẫn hiện ở `:5555`. S22 không
  bị ảnh hưởng (chỉ đo mock/proxy). Nhưng T23-1 có **2 bề mặt theo PERSONA** (bản admin đầy đủ vs
  bản gọn cho khách): dựng 2 instance trên 2 port rồi tưởng đã cô lập 2 phiên là **sai** — cả hai
  dùng chung cookie, dễ ra kết luận "khách thấy được bảng admin" hoặc ngược lại mà thực ra là phép
  đo tự nhiễm. Cô lập bằng **cửa sổ ẩn danh / profile Chrome khác / xoá cookie giữa 2 lượt**, không
  bằng đổi port. Ghi vào Verification của task khi dispatch.
- T23-2 chạm vùng tiền lúc PR#9 vẫn treo. Nếu sếp chốt vớt thêm gì ở `verdict.py` thì làm SAU T23-2,
  không song song.

---

## HỢP ĐỒNG API (architect chốt — contract-first để BE/FE chạy SONG SONG, khuôn đã thắng ở S16 "ráp 0 lệch")

`GET /api/agent-surface` — admin. Chỉ đọc, không tham số. **Mọi field DẪN XUẤT, không hằng viết tay.**
```jsonc
{
  "generated_at": "2026-08-24T15:00:00Z",
  "roles": [{
    "role": "credit",
    "tools": [{
      "name": "credit_assess",
      "desc": "<SCHEMAS[tool]['mô tả']>",
      "params": ["owner_id", "loan_amount_vnd", "..."],
      "write": false,                    // Khối 2 — SUY TỪ SQL
      "declared_read_only": true,        // Khối 2 — từ ANNOTATIONS, null nếu LAB không khai
      "mismatch": false,                 // true ⟺ declared_read_only=true NHƯNG write=true
      "gated": false,                    // ∈ GATED_WHITELIST
      "tables": ["customers", "cic_records"],   // Khối 3
      // ⚠️ SỬA 24/8 sau khi ráp lệch (lỗi SPEC của architect — xem dưới). 2 field MÁY ĐỌC quyết
      // định cách render; `tables_source` CHỈ để hiển thị cho người, CẤM dùng làm control-flow.
      // TÊN CHỐT CUỐI (24/8, sau khi đối chiếu code THẬT — FE rẽ nhánh CHỈ theo 2 field này):
      "tables_known": true,                 // false ⟺ không trích được bảng nào
      "tables_possibly_incomplete": false,  // true ⟺ CÓ bảng nhưng có thể THIẾU. Lưu ý POLARITY
                                            // NGƯỢC với field trên — cố ý giữ tên BE đã build+test,
                                            // đổi tên gây churn vô ích; bù lại phải đọc kỹ dấu.
      "tables_provenance": {"direct": [], "via_calls": []},  // truy nguồn; `tables` = hợp của 2 tập
      "tables_source": "sql-static+call-follow"   // chuỗi NGƯỜI ĐỌC, value space MỞ
    }]
  }],
  "vo_tools": [{ "name": "orch_dispatch", "server": "orch" }],
  "guarantees": [{                       // Khối 4 — bộ ba, thiếu 1 trong 3 thì KHÔNG được xuất hiện
    "claim_vi": "Không tự giải ngân — mọi lệnh tiền phải qua phiếu duyệt",
    "mechanism": "GATED_WHITELIST + _gated_txn 4 bước",
    "proof_tests": ["backend/tests/test_gated.py::<tên test>"]
  }],
  "counters": { "tools_total": 0, "tools_gated": 0, "tables_unresolved": 0, "mismatches": 0 }
}
```
`GET /api/agent-surface/blocked?limit=&conv_id=` — admin. **Luôn trả CẢ MẪU SỐ:**
```jsonc
{ "total_tool_calls": 1234, "blocked_count": 7,
  "rows": [{ "ts": "...", "conv_id": "...", "actor": "credit", "tool": "cust_get",
             "code": "not_your_data", "message": "<message 4-field>", "story_vi": "<T23-4>" }] }
```
`rows` rỗng + `blocked_count: 0` + `total_tool_calls > 0` = "cái lồng chưa cần bật" (khác hẳn
`total_tool_calls: 0` = phép đo hỏng). FE **phải hiển thị cả hai số**, không được chỉ vẽ danh sách.

### ⚠️ Lỗi SPEC của architect + luật rút ra (24/8, bắt được lúc review, TRƯỚC khi ship)
Bản hợp đồng ĐẦU chỉ ghi `"tables_source": "sql-static" // hoặc "không trích được"` — đọc như một
**cặp nhị phân**. BE (đúng nhu cầu thật) sinh ra ≥4 giá trị: `sql-static` · `sql-static+call-follow`
· `sql-static+gated` · `+ " (có thể thiếu …)"`. FE (đúng theo chữ tao viết) code
`if (source !== 'sql-static') → "⚠ không xác định được"`.
**Hậu quả nếu ship:** `ops_disburse` (`sql-static+gated`) và `legal_classify_profile` (13 bảng nhờ
call-follow) đều bị **giấu sạch danh sách bảng** và hiện "không xác định được" — tức tờ khai an toàn
**nói ÍT hơn sự thật ở đúng 2 dòng nhạy cảm nhất**. Cả 2 suite đều XANH vì mock của FE chỉ gieo đúng
2 giá trị mà spec liệt kê: **mock khớp GIẢ ĐỊNH, không khớp THỰC TẾ.**
**Gốc là lỗi của tao, không phải của BE hay FE** — contract-first mà không khoá **VALUE SPACE** của
một field thì mới khoá được nửa hợp đồng.
**Hai luật cho mọi hợp đồng sau này:**
1. **Chuỗi HIỂN THỊ không bao giờ là đầu vào của luồng điều khiển.** Muốn rẽ nhánh → field máy-đọc
   (bool/enum đóng). Nếu không, sửa một nhãn tiếng Việt = đổi hành vi UI, không ai thấy trước.
2. **Field nào FE phải rẽ nhánh theo → hợp đồng PHẢI liệt kê ĐỦ value space** (hoặc khai "mở, cấm
   rẽ nhánh"). Ví dụ đúng ở ngay hợp đồng này: `declared_read_only: true|false|null` — 3 giá trị
   đóng, FE không đoán được sai.

---

## Kickoff — 2026-08-24

**Drift since plan:** none về nội dung — plan viết cùng ngày, lead duyệt nguyên khung. **3 bổ sung
của lead + 1 chốt kiến trúc của sếp** đã nhập vào plan (dưới). Baseline xác nhận lại tại kickoff:
BE **622**/14-skip · FE **336** (số đóng S22, architect tự chạy).

**Plan revisions (nhập từ duyệt của lead):**
1. **Khối 4 — ràng buộc SIẾT của lead:** 3 test MỚI phải là **"đi qua CÙNG CÁI CỬA agent đi rồi bị
   từ chối"**, KHÔNG phải unit-assert trên một hằng số. Lý do lead đưa và tao đồng ý: *bảng nói "nó
   không làm được X" mà test chỉ khẳng định "biến X bằng false" thì mệnh đề phủ định vẫn là lời hứa,
   chỉ là lời hứa có mã số.* Chấp nhận test đắt hơn ở đúng 3 dòng này.
   **Giới hạn TRUNG THỰC architect phải nói rõ (đã báo lead):** "cửa agent đi" ở đây = **handler
   THẬT do `mount_role()` dựng ra** (cùng đường mà SDK gọi), KHÔNG phải spawn một LLM sống để nó tự
   thử vi phạm. Spawn LLM thật thì phi tất định, đắt, và FAIL của nó không phân biệt được "cơ chế
   chặn" với "model không nghĩ ra cách". Đi qua handler thật là mức mạnh nhất mà vẫn tất định — và
   nó vẫn mạnh hơn hẳn assert-trên-hằng-số vì nó chạy qua toàn bộ wrapper (param-guard →
   `inject_owner_arg` → `read_scope_refusal` → gated). Ghi giới hạn này vào output của khối 4, đừng
   để bảng ngụ ý nhiều hơn nó chứng minh được.
2. **Bản khai quyền cho KHÁCH — câu chữ KHÔNG phải việc của đội build:** lead soạn → **sếp duyệt**
   (đây là lời hứa của ngân hàng với người dùng, hướng-ra-ngoài). FE build tầng dữ liệu + **chỗ đặt
   chữ với placeholder RÕ RÀNG**; **cấm để tiến độ chờ wording**.
3. **Mẫu số ở T23-1b + không-build-nút-thử-chạm-lồng:** lead duyệt cả hai.

**Chốt kiến trúc của sếp — ghi vào đây vì nó ĐỊNH HƯỚNG S24, không đổi task S23:**
**KHÔNG xây bàn làm việc cho RM — NỐI vào hệ duyệt RM đã có.** RM đã có công cụ custom hỗ trợ tận
răng; và bàn duyệt của PR#9 sinh ra để duyệt yêu cầu từ agent của KHÁCH — mà khách chưa có, tức
con-gà-quả-trứng. Kiến trúc đúng có **hai đầu, không đầu nào là màn hình mới cho RM**: phía khách
**NHÚNG** (SDK), phía ngân hàng **NỐI API / chuẩn hoá định dạng** đẩy thẳng vào hệ duyệt sẵn có.
Hệ quả trực tiếp: `case_intake` của PR#9 là chiều **VÀO**, thứ mình cần là chiều **RA** → S24 phải
thiết kế **HỢP ĐỒNG ĐẦU RA** (tờ trình + bằng chứng + đề xuất + dấu vết) như **công dân hạng nhất**,
không phải phụ phẩm của một màn hình. **Màn duyệt tự làm hiện tại = GIÀN GIÁO DEMO** — ghi rõ để
sau không ai đầu tư vào nó. Chi tiết: `handoff/04-luan-diem-san-pham.md`.

**Final task list (chốt dispatch):**
- T23-1a → backend (dẫn xuất + `GET /api/agent-surface`) — thêm 1 tool giả vào bản nháp thì bảng TỰ hiện nó.
- T23-1a-fe → frontend (bảng admin + bản gọn cho khách, chữ placeholder) — theo hợp đồng trên.
- T23-1b → backend (`/blocked` + mẫu số) → frontend (ghép cùng màn).
- T23-2 → backend, **ĐI MỘT MÌNH** (vùng tiền, review riêng, không lẫn task khác).
- T23-4 → backend (`story_vi`) → frontend, làm sau T23-1b một nhịp để dùng chung khung bảng.

**Thứ tự thi hành:** T23-1a (BE) ∥ T23-1a-fe (FE, bám hợp đồng) khởi động NGAY, song song.
T23-1b nối đuôi T23-1a ở BE. T23-2 dispatch riêng khi backend rảnh tay khỏi T23-1a. T23-4 cuối.
Tester: verify T23-1a trước, **cô lập persona bằng cửa sổ ẩn danh/profile khác — KHÔNG bằng đổi
port** (bẫy cookie, xem Rủi ro).
