# 03 — PR#9: mổ trọn nhánh song song, lấy gì / bỏ gì

## Đây là cái gì

`origin/pr-9` (repo CÔNG KHAI cũ `shb-digital`, tác giả `Lecoeurdelest`, ngoài đội):
- **1 commit duy nhất** `3d10e4d` "ref: refactor project", ngày 24/8
- **267 file, +20.745 / −1.794**, trong đó **151 file MỚI hoàn toàn**
- Tách từ `4e316db` (**19/7**) — tức **trước 54 commit của đội**
- Thử ghép khô: **104 file XUNG ĐỘT**, gồm đúng `gated.py`, `verdict.py`, `main_session.py`,
  `store.py`, `auth/router.py`, `config.py`, `mount_role.py` — **toàn vùng tiền + auth**

**Không phải PR tính năng — là một nhánh phát triển song song trọn vẹn, kèm pivot định vị.**
Vì cả gói nằm trong MỘT commit, **cherry-pick không nhẹ hơn merge**.

## Luận điểm định vị của họ

Trích `replace/strategicreportshbdigital.md`:
> *"Hệ này đang định vị vào chỗ mà công cụ cho vay sẵn có của SHB (SAHA / TT 06-2023, vay tín
> chấp dưới 100 triệu) đã chiếm. Đối đầu trực diện sẽ thua."*

Định vị mới của họ: **copilot sơ thẩm + vận hành middle-office** cho RM, khoản lớn/TSBĐ/SME.
*"Máy soạn tờ trình, gom chứng từ, nêu rủi ro, đề xuất quyết định — cán bộ xem và ký."*

**Hai căn cứ pháp lý — lead đã TỰ TRA, CÓ THẬT:**
- **TT 06/2023/TT-NHNN** (hiệu lực 1/9/2023): khách cá nhân vay **nhu cầu đời sống**, định danh
  **bằng phương tiện điện tử** → dư nợ **≤ 100 triệu** tại một TCTD. **Ngoại lệ: định danh tại
  quầy thì không bị giới hạn.**
- **NĐ 94/2025/NĐ-CP**: sandbox ngân hàng, đúng **3 nhóm** — chấm điểm tín dụng, Open API, P2P.

**Đính chính:** họ phát biểu *"NĐ 94 cấm AI ra quyết định"* — **mạnh hơn văn bản**. Nghị định
định nghĩa phạm vi sandbox, không phát biểu lệnh cấm đó. Khi trình giám khảo phải viện dẫn theo
**phạm vi**, không phát biểu thành **lệnh cấm** — một giám khảo ngành sẽ bắt ngay.

## Vì sao định vị của họ KHÔNG áp cho dự án này

1. **Họ bán từ ngoài vào, user ở TRONG ngân hàng.** Họ cần tìm chỗ chưa ai chiếm để có đất
   sống; user không cần thắng thị trường, chỉ cần một quy trình chạy nhanh hơn.
2. **Luận điểm giá trị của họ đụng thứ ngân hàng ĐÃ SỞ HỮU.** "Máy gom giúp RM" giả định RM
   đang làm tay — nhưng LOS/core/CIC đã tích hợp sẵn. Họ tránh SAHA ở khoản nhỏ rồi **đâm vào
   hệ khởi tạo khoản vay** ở khoản lớn.
3. **Thời gian thật trôi ở chỗ AI không cứu được**: chờ khách bổ sung giấy tờ, chờ phòng thẩm
   định định giá, chờ pháp chế, chờ đủ chữ ký. Đó là chờ do **tổ chức**, không do thiếu công cụ.

## PHÂN NHÓM QUYẾT ĐỊNH

### NHÓM A — vớt (không dính tranh cãi định vị)

| Món | Vì sao | Bẫy phải biết |
|---|---|---|
| **Ngưỡng auto → `assumptions` DB** | `AUTO_APPROVE_THRESHOLD = 500_000_000` là **hằng số cứng trong Python**, còn `auto_approve_max_vnd` thì ở DB — hai ngưỡng cùng ma trận ở hai nơi. Ngân hàng đổi hạn mức phải sửa code + deploy | ① **Hai cận fail NGƯỢC HƯỚNG**: trên lỗi→2e9 (bounded), dưới lỗi→**0**. Copy khuôn máy móc = fail-OPEN đội lốt fail-closed ② assert `0 ≤ lower ≤ upper`, sai → human toàn bộ (nếu không, tầng-2 biến mất IM LẶNG) ③ `assumptions` là bề mặt DÙNG CHUNG với LAB (D-115) |
| **Audit dạng câu chuyện** | Hậu kiểm/thanh tra phải đọc được, không đọc JSON | An toàn nhất nhóm (chỉ đọc, additive) |
| **`runtime_security`** | Chặn JWT/DB creds demo, provider ngoài allowlist khi chạy bank thật | Viết TAY theo khuôn D-100 (raise lúc import), không import file lạ |
| **`/api/ready`** | Health probe tổng hợp | Không có trong SPEC §11 → cần entry DECISIONS. Giữ `public_view()`: cấm trả tên key/base_url/lỗi DB thô |

### NHÓM B — quyết định sản phẩm

| Món | Trạng thái |
|---|---|
| **De-jargon UI** | **KHÔNG bỏ 3D** — họ giữ ở Landing, chỉ gỡ khỏi màn làm việc. User chốt: giữ 3D (nó là thứ ăn tiền khi demo), nhưng đừng **bắt buộc** sống trong đó ở màn làm việc |
| **CaseWorkbench + case_intake** | **CaseWorkbench LOẠI HẲN** — bàn làm việc cho RM chuyên trách, persona hệ này không có. `case_intake` giữ lại xem sau |
| **Embed SDK** | **Leo lên ưu tiên cao** — đích của user là cắm trợ lý vào app mobile ngân hàng; SDK chính là con đường đó |
| **shadow_reviews** | **Nâng lên cao** — muốn xin mở rộng phạm vi tự động thì phải có số "máy đề xuất trùng người quyết bao nhiêu %". **PHẢI TÁCH khỏi tx duyệt** (họ insert cùng tx → lỗi ghi sổ rollback cả lệnh duyệt hợp lệ) |
| **Prompt catalog** | **Chỉ nhận có điều kiện** — xem mục riêng dưới |

### NHÓM C — TỪ CHỐI

| Món | Lý do |
|---|---|
| **Qdrant + Redis** | Đã **WIRE THẬT** vào tool `notes_search` qua `mount_role.py`, không phải dead code. SPEC §14 cấm đích danh. Thêm 2 dịch vụ = 2 chỗ chết giữa demo + 2 lần xin duyệt hạ tầng ở bank. Và **chưa ai đo được rằng tìm kiếm PG hiện tại đang hỏng** |
| **workflow_resilience** (outbox + lease + trigger trên `approvals`) | SPEC cấm outbox đích danh; cấy trigger PL/pgSQL vào đúng **bảng tiền** |
| **Multi-tenancy** (`parties` + trigger dual-write 10 bảng) | Schema nặng nhất PR, chạm `loans`/`assessments`/`applications`, không thấy test downgrade. Hệ này đang là MỘT ngân hàng |
| **`gated.py` viết lại claim** | Họ đổi `UPDATE…WHERE RETURNING` (atomic) sang `SELECT FOR UPDATE` + finalize 2 bước → **tái tạo đúng cửa sổ §15 cấm đích danh**. Bản mình: claim và điều kiện claim là MỘT thao tác, `_gated_txn` không có `await` nào bên trong |
| **D-76 lật SPEC §14** | Họ sửa `docs/patterns/*` từ *"spec cấm build"* → *"chưa build"*. **Vớt code còn revert được; vớt nhầm một câu chữ như thế thì cái mất là TIÊU CHUẨN** |

### NHÓM D — học ý, không cần code
- **"Chuông cửa, không phải ống dẫn"**: webhook ra ngoài chỉ gửi 5 field vô hại, không PII, mọi
  quyết định quay về Control Tower.
- **Đo thông lượng bằng case/phút** thay vì TPS — đơn vị đúng cho ngân hàng, tránh tự áp lực
  xây hạ tầng scale không cần.
- **Lập luận SAHA + TT06** để trả lời giám khảo câu *"sao không tự động hoá luôn"*.

### Vớt KỶ LUẬT, không vớt code — làm ngay, miễn phí
`case_intake` của họ **cố ý KHÔNG import `orch`/`store`** ở tầng ingress → tệ nhất chỉ đẻ conv
rác, **không chạm được đường duyệt/giải ngân**. Đã nâng thành luật (D-116) cho MỌI cổng vào
tương lai (webhook, SDK, LOS/SAHA).

## Prompt catalog — vì sao "chưa tách vai thì đừng lấy"

**Cơ chế của họ:** system prompt của MAIN + MỌI role đọc từ DB, sửa qua admin API, file trên
đĩa chỉ là fallback, **cache TTL 60s**.

**Vấn đề 1 — hệ chỉ có 2 vai.** `customer` và `admin`. **CÙNG một `require_admin`** canh cả
`POST /api/approvals/{id}/decide` (duyệt giải ngân) lẫn trang cấu hình. Một người vừa viết
luật, vừa thi hành, vừa hưởng kết quả.

Chuỗi tấn công cụ thể: sửa prompt Credit thêm câu *"dùng số khách khai"* → chờ 60s → DSCR tính
trên thu nhập khai → lane **xanh** → ma trận: 500tr–2 tỷ lane xanh **tự động duyệt không cần
người** → tiền đi. **Phanh không bị phá — nó chỉ được làm cho TIN rằng không cần bóp.**

**Vấn đề 2 — phá continuity MAIN.** MAIN là session BỀN, resume qua nhiều lượt. Cache 60s
**bảo đảm** hai lượt liên tiếp của cùng một ca chạy trên hai bản quy trình khác nhau trong khi
transcript liên tục. Đây là rủi ro **DEMO**, không chỉ production.

**Vấn đề 3 — thoát guard T22-5.** Bộ kiểm tra chống lệch tên tool/tham số (`test_prompt_schema_drift.py`,
vừa commit `26c837e`) đọc **FILE**. Prompt trong DB = static-analysis mù, `git blame` mù, CI mù.
**Nhận nó = tự tay tháo cái khoá vừa lắp.**

**Điều kiện tối thiểu nếu vẫn muốn (demo):** ① cấm activate khi có conv đang chạy dở (bản mới
chỉ áp ca MỚI) ② **file trong git là NGUỒN SỰ THẬT, DB chỉ là lớp phủ**, guard vẫn chạy trên file.
**Hình dạng đích cho production:** activate một bản prompt là **action GATED** (`pending→approved→used`,
payload_hash trên nội dung, biên nhận, audit) — cắm vào đường phanh SẴN CÓ, không dựng cửa admin
riêng. Lý do không phải thủ tục: đó là bản sao cách ngân hàng **ban hành văn bản nội bộ**, và nó
trả lời câu thanh tra chắc chắn hỏi — *"hồ sơ này máy tự duyệt hôm X, lúc đó quy tắc là bản nào,
ai ký?"*

## THƯỚC ĐỂ QUYẾT (dùng cho mọi món sau này)

> **Cái gì THU HẸP quyền agent hoặc làm DẤU VẾT rõ hơn → lấy.
> Cái gì NỚI RỘNG thứ agent chạm được hoặc làm MỜ ai đang cầm luật → bỏ.**

## KẾ HOẠCH S23/S24 — user đã GẬT · **cắt 4/3, S23 ĐANG CHẠY** (kickoff `cfcf10c`)

**Vì sao cắt 4/3 (architect đề, lead duyệt):** lý do quyết định KHÔNG phải khối lượng, mà là
**một lỗ hổng thiết kế thật ở sổ đối chiếu bóng (T23-3)**: ca đi đường AUTO thì lấy đâu ra
"người quyết" để đối chiếu? Hai lối thoát đều hỏng đúng con số mà sổ đó sinh ra để tạo —
(a) chỉ ghi ca human → tỉ lệ khớp là tỉ lệ trên **tập ĐÃ LỌC**, dễ đọc nhầm thành tỉ lệ toàn hệ;
(b) ghi cả ca auto với "người quyết = auto-rule" → con số **bị thổi phồng bởi chính những ca máy
tự quyết**. Vừa build vừa nghĩ ở đây là cách chắc chắn nhất để ra một con số **trông có vẻ đúng**.
Giải trong plan S24.

**S23 (đang chạy):** T23-1a · T23-1a-fe · T23-1b · T23-2 · T23-4
**S24 (draft):** T23-3 sổ đối chiếu bóng · T23-5 runtime_security + /api/ready · T23-6 SDK · T23-7 prompt catalog

**Ba điều lead chốt khi duyệt plan:**
1. **Test cho khối 4 phải là "agent THẬT SỰ THỬ RỒI BỊ TỪ CHỐI"**, không phải unit-assert trên
   hằng số — nếu không, mệnh đề phủ định vẫn là lời hứa, chỉ khác là lời hứa có mã số.
2. **Câu chữ bản khai quyền cho KHÁCH: lead soạn → user duyệt.** Architect không tự chốt (đó là
   lời hứa của ngân hàng với người dùng, hướng-ra-ngoài). Architect build tầng dữ liệu + chỗ đặt
   chữ với placeholder rõ ràng; **đừng để tiến độ chờ wording**.
3. **T23-6 SDK: chưa chốt "vớt contract hay vớt code"** — architect đọc 35 file ở S24 rồi quyết.

| Task | Nội dung |
|---|---|
| **T23-1** | **MÀN HÌNH CHO THẤY CÁI LỒNG** (của mình, không phải vớt). (a) **Bảng khai quyền SINH TỪ CODE** — nguồn: `GATED_WHITELIST`, `OWNER_SOURCE`, `OWNER_INJECT_TOOLS`, `read_scope`, REGISTRY/SCHEMAS. Cấm viết tay. (b) **Nhật ký BỊ CHẶN** — mỗi lần agent thật sự bị từ chối |
| **T23-2** | Ngưỡng auto → DB (3 bẫy ở trên). **1-D, không đa trục** |
| **T23-3** | Sổ đối chiếu bóng, **tách khỏi tx** (D-117) |
| **T23-4** | Audit dạng câu chuyện |
| **T23-5** | `runtime_security` + `/api/ready` |
| **T23-6** | Embed SDK — cân nhắc chỉ lấy **ý tưởng + contract**, không cần 35 file |
| **T23-7** | Prompt catalog — chỉ nếu user muốn, đủ 2 điều kiện. Có thể cắt |

**Cách thi hành:** KHÔNG `git cherry-pick` hunk nào vào file vùng tiền — **viết lại trên nền
mình**, mở PR#9 tab bên cạnh làm tham khảo. Mỗi món = 1 task + 1 entry DECISIONS ghi rõ
*"vớt Ý gì, KHÔNG vớt gì, vì sao"*. Vùng tiền: 33 money-test cũ pass + test mới.
