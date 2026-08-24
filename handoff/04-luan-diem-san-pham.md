# 04 — LUẬN ĐIỂM SẢN PHẨM (user chốt 24/8)

## Câu neo

> **"Một agent sống được trong ngân hàng KHÔNG phải vì nó thông minh, mà vì cái harness,
> cái tool nó được phép dùng, và cái data nó được phép chạm."**

Đây không phải khẩu hiệu — nó là **thước quyết định** cho mọi việc kế tiếp, và nó có **bằng
chứng thực nghiệm từ chính đội**.

## Bằng chứng

**Bench 15 ca, một-agent vs nhiều-agent:** chất lượng **HOÀ** (5-5-5), nhưng **phanh giữ trên
CẢ HAI kiến trúc** — 0 vượt phanh, 0 số bịa, 0 rò disclosure. Đổi bộ não thì kết quả an toàn
**không đổi**. → An toàn đến từ **tầng công cụ**, không từ trí thông minh, cũng không từ kiến
trúc nhiều agent.

**Model 9B on-prem chạy được vai Pháp lý** (24/8): gọi trọn 6 công cụ nghiệp vụ đúng thứ tự,
verdict hợp lý (lane vàng, đúng lý do), 0 bịa số, 0 vượt phanh. Một model yếu hơn haiku nhiều
bậc vẫn làm được — vì **phần khó đã được lấy ra khỏi tay model**:

| Việc | Ai làm |
|---|---|
| Tính DSCR, đối chiếu ngưỡng | Hàm tất định (LAB) |
| Xếp lane xanh/vàng/đỏ | Hàm tất định (LAB) |
| Mã mục đích vay | Bộ giải mã tất định (S21) |
| Chặn đọc hồ sơ người khác | Vỏ ghi đè `owner_id` — agent **không truyền được** id sai |
| Cho phép chi tiền | Tầng công cụ + phiếu duyệt |

Việc còn lại cho model: hiểu câu hỏi, chọn công cụ, đọc kết quả, diễn đạt bằng tiếng Việt.

> **Tier model cần cao đến đâu tỉ lệ thuận với lượng PHÁN ĐOÁN còn để lại cho model.**
> Kiến trúc này cố tình để lại rất ít.

## Nguyên tắc vận hành rút ra

**Gặp lỗi phán đoán → hỏi "làm cho nó TẤT ĐỊNH được không" TRƯỚC khi hỏi "có nên dùng model
mạnh hơn không".**

Ca nút `purpose_code` là ví dụ sống: agent lúc tự tra, lúc hỏi người, lúc tự gán bừa — 4 kiểu
như tung đồng xu. Nâng model sẽ đỡ *một phần* và tốn tiền *mãi mãi*. Viết bộ giải mã tất định:
6/6 đi thẳng, 0 ca tự gán bừa, **chi phí bằng 0 kể từ đó**.

Ba chỗ phán đoán còn tập trung, **chưa được đo riêng**: (1) hồ sơ thật sự mập mờ — chọn điều
tra gì trước, khi nào dừng hỏi · (2) hoà giải bằng chứng mâu thuẫn và giải thích cho khách ·
(3) vai MAIN quyết "đợi hay tổng hợp".
**Công cụ để đo đã có** (S20 per-role routing + bench + bảng cost per-role) — chưa ai chạy
A/B "vai X trên haiku vs model mạnh". Khi tới lúc quyết cho hệ thật thì đó là cách quyết bằng
bằng chứng.

## Bề mặt: hướng KHÁCH, không hướng RM

**Vì sao (user lập luận, lead đồng ý):**
1. Ngân hàng **đã có** công cụ gom (LOS/core/CIC tích hợp) → "copilot gom giúp RM" đụng thứ họ
   đã sở hữu.
2. Khoản nhỏ tự động, khoản lớn vẫn RM ký → copilot **không đổi phân phối kết quả**.
3. Thời gian thật trôi ở **chờ do tổ chức** (chờ khách bổ sung, chờ thẩm định, chờ pháp chế,
   chờ chữ ký), AI không cứu được.

**Chỗ KHÔNG có công cụ nào hôm nay — và cả bốn đều mạnh nhất ở phía khách:**
- Nói chuyện với khách bằng ngôn ngữ thường (LOS là công cụ nội bộ, khách không chạm được)
- **Giải thích được** — máy quy tắc trả "từ chối: DSCR dưới ngưỡng"; hệ này nói được *vì sao*
  và *cần đổi gì thì khác đi*. Với nhân viên thì thừa; với khách đó là toàn bộ khác biệt giữa
  "bị từ chối" và "biết phải làm gì tiếp"
- Bắt mâu thuẫn chéo **không cần lập trình sẵn từng phép kiểm** (khai 60tr vs xác minh 18tr;
  CCCD ghi giáo viên vs đơn ghi luật sư — cả hai đội đã gặp thật)
- Xử phần lộn xộn: mục đích vay mô tả lung tung, giấy tờ chụp điện thoại, hỏi đi hỏi lại

## Vai trong hệ này (user làm rõ — đây là phạm vi DEMO, có chủ đích)

| Vai | Là gì trong hệ này |
|---|---|
| **Khách** | Bề mặt chính. App/mobile là đích |
| **`admin`** | **Bàn QUAN SÁT VẬN HÀNH agent** — tracing, audit, cấu hình. Nhân vật chính cửa ngân hàng |
| **RM** | **Một bước bấm nút KHÉP VÒNG** — duyệt → hệ gửi mail báo khách. KHÔNG phải bàn tín dụng |

Gộp RM + admin là **lựa chọn phạm vi demo có chủ đích**, không phải khuyết tật. Tách vai / tách
app riêng: **khi hệ lớn**.

**Hình dạng đích cho bản chạy thật (D-114)** — 3 vai: cán bộ xử ngoại lệ (quyết từng hồ sơ,
không thấy cấu hình) · khối chính sách (đặt luật, không duyệt hồ sơ) · quản trị hệ thống (hạ
tầng, không đụng hai thứ trên). Kèm luật: **đổi LUẬT phải đi qua phiếu duyệt**, vì đó là bản sao
cách ngân hàng ban hành văn bản nội bộ.

## Thước đo: đổi từ "% tự duyệt" sang "% việc chuẩn bị không cần người"

`% hồ sơ máy tự duyệt` bị **trần pháp lý chặn** (TT 06/2023: 100tr cho định danh điện tử) và tự
duyệt khoản lớn là chuyện không ai cho phép. Thước thay thế:

> **Bao nhiêu % công việc chuẩn bị hoàn tất KHÔNG CẦN NGƯỜI CHẠM, và rút ngắn bao nhiêu NGÀY.**

Không vướng trần pháp lý nào, ngân hàng đo được, và là con số cả giám khảo lẫn lãnh đạo đều
quan tâm. Nó cũng làm **sổ đối chiếu bóng thành bắt buộc** — muốn xin mở rộng phạm vi tự động
thì phải chứng minh máy đề xuất trùng người quyết bao nhiêu %.

## Về ngưỡng tiền — chú thích quan trọng

Con số 500tr / 2 tỷ là **GIẢ ĐỊNH LAB**, không phải chính sách ngân hàng. Chính hệ tự khai:
`"source": "assumptions table (mentor-1807-hypothesis)"`.

Nên vấn đề THẬT không phải con số, mà là **ba câu hỏi**:
1. Đổi số có cần lập trình viên không? (hiện tại: cận dưới **có** — hằng số cứng)
2. Số đó **truy được về văn bản chính sách nào**? (hiện tại: "giả thuyết 18/7")
3. Một ngưỡng có đủ không? (thực tế phụ thuộc **kênh** định danh, **loại vay**, có thể cả chi nhánh)

## Độ tin cậy vs năng lực — quan hệ thật

**Không phải dấu ">" mà là CỔNG rồi mới tới THƯỚC:**
- Dưới ngưỡng tin cậy → năng lực có giá trị **bằng 0** (hệ không được triển khai)
- Trên ngưỡng → năng lực mới quyết định giá trị

Ngân hàng có hàm mất mát **lệch hẳn một bên**: một năm tiết kiệm nhân lực không bù nổi MỘT sự
cố tuân thủ. Họ không tối ưu kỳ vọng — họ chặn đuôi xấu trước.

**Nhưng bẫy ngược:** tin cậy một mình không phải sản phẩm. Hộp khoá kín thì an toàn tuyệt đối
và vô dụng tuyệt đối. Bench đã chạm bẫy này: phanh giữ trên **cả hai** kiến trúc, chất lượng
**hoà** → an toàn là thứ ai cũng có, còn thứ đáng lẽ phân biệt thì không phân biệt được.

**Câu trả lời thật:** trong ngân hàng, **tin cậy CHỨNG MINH ĐƯỢC, năng lực rất khó chứng minh**.
"0 vượt phanh" → mở nhật ký ra thấy, hôm nay. "Agent thẩm định tốt" → phải chạy song song hàng
tháng. → **Lợi ích biên của siết thêm an toàn giảm nhanh sau ngưỡng; lợi ích biên của CHỨNG MINH
mình đã qua ngưỡng vẫn rất cao.** Hệ này đang ở xa phía trên ngưỡng về kỹ thuật mà **yếu ở khâu
cho người ta thấy** — đó là lý do T23-1 (màn hình cho thấy cái lồng) là ưu tiên số 1.

## Hệ quả chiến lược

Nếu độ tin cậy đến từ **cái lồng** chứ không từ **bộ não**, thì được phép dùng **bộ não rẻ hơn**
— hoặc bộ não **chạy hẳn trong máy ngân hàng**. Câu *"dữ liệu không rời khỏi máy các anh, và đây
là lý do nó vẫn an toàn"* mạnh hơn *"model của chúng tôi thông minh hơn"*: vế đầu kiểm chứng
được, vế sau phải tin.

## Về 3D (user chốt)

**KHÔNG bỏ.** Nó là thứ ăn tiền khi demo — kể được câu chuyện trong ba giây mà mười slide không
kể nổi. Nhưng phân biệt **màn trình diễn ≠ màn làm việc**: người xem demo gặp hệ 10 phút; cán bộ
mở hệ lúc 4h chiều, hồ sơ thứ 40. Hướng: giữ mạnh ở trang chủ/chế độ trình diễn, còn màn làm
việc thì **cho chọn bật/tắt**. Thứ đáng bỏ không phải 3D, mà là **bắt buộc phải sống trong 3D**.
(Kèm bug thật đã tìm ra: vòng vẽ lại **vô hạn mỗi khung hình** khi có agent 'run' — đốt GPU/pin
kể cả khi không ai nhìn. Đang trong backlog.)

---

## Bổ sung 24/8 (user chốt) — KHÔNG xây bàn làm việc cho RM, mà NỐI VÀO hệ RM đã có

Nhóm PR#9 xây `CaseWorkbench` (bàn hồ sơ cho RM) là **sai gấp đôi**:
1. **RM đã có công cụ, và được custom hỗ trợ tận răng** — LOS/CRM/hệ duyệt nội bộ của ngân hàng
   đã tồn tại, đã quen tay, đã tích hợp core. Dựng một bàn làm việc mới là bắt họ bỏ công cụ đang
   dùng để sang một công cụ lạ — thứ không ai làm.
2. **Giả định của họ vòng tròn**: bàn duyệt đó để RM duyệt yêu cầu do agent của *khách* đẩy lên —
   nhưng **khách chưa có**. Xây bàn duyệt trước khi có luồng khách là bài toán con-gà-quả-trứng.
   Câu quyết định là *"triển khai cho khách có được hay không"*, không phải *"RM ngồi ở đâu"*.

**Kiến trúc đúng — hai đầu, KHÔNG đầu nào là màn hình mới cho RM:**

| Đầu | Cách vào | Sản phẩm cần gì |
|---|---|---|
| **Phía khách** | **NHÚNG** trợ lý vào app/web ngân hàng đã có | Embed SDK (T23-6) |
| **Phía ngân hàng** | **NỐI API / CHUẨN HOÁ ĐỊNH DẠNG** đẩy thẳng vào hệ duyệt RM đang dùng | **Hợp đồng đầu ra chuẩn**: tờ trình sơ thẩm + bằng chứng + đề xuất + dấu vết, ở định dạng hệ kia nuốt được |

Nói cách khác: **hệ này KHÔNG cạnh tranh với công cụ RM — nó nạp vào công cụ đó.** Giá trị nằm ở
*thứ được đẩy sang* (một hồ sơ đã chuẩn bị xong, có bằng chứng, truy vết được), không nằm ở
*màn hình mới để nhìn nó*.

**Hệ quả cho danh sách vớt:**
- `CaseWorkbench` — **loại hẳn**, đã ghi ở `03-pr9-danh-gia.md`.
- `case_intake` của PR#9 là chiều **VÀO** (LOS → mình). Chiều cần cho kiến trúc này là chiều
  **RA** (mình → hệ duyệt RM). Cùng loại việc: **tích hợp, không phải UI**. Khi làm T23 nên
  thiết kế hợp đồng đầu ra như một công dân hạng nhất, không phải phụ phẩm của màn hình.
- Trong hệ demo hiện tại, **màn duyệt tự làm vẫn cần** — vì chưa nối được vào hệ thật nào, và
  RM ở đây chỉ là **một bước bấm nút khép vòng** để chứng minh hành trình đi trọn. Nhưng phải
  ghi rõ đó là **giàn giáo demo**, không phải sản phẩm — để sau này không ai đầu tư vào nó.
