# Q&A giám khảo — câu hỏi dự kiến + trả lời mẫu (chuẩn bị 19/7)

> Nguyên tắc trả lời: **số nào cũng có nguồn, yếu chỗ nào nhận chỗ đó** — trung thực là điểm mạnh
> đã được chứng minh bán được (bench 5-5-5 tự công bố). Mỗi câu kèm con trỏ demo "mở gì cho xem".

Số liệu chốt khi trả lời: **448 test backend + 292 test frontend (~740)** · 15 kịch bản bench ·
0 vượt phanh/0 số bịa · wiki 82 trang · 2.215 ghi chú vector · 4 SUB + 1 MAIN.
⚠️ Landing đang in "448 + 231" (số cũ trước đợt polish) — nếu kịp thì micro-update, không thì
trả lời miệng "231 là mốc đầu tuần, hiện 292".

---

## A. Giám khảo VAI NGƯỜI DÙNG (trải nghiệm)

**A1. "Tôi không biết gõ gì thì sao?"**
→ Ca mới có sẵn 4 câu gợi ý theo vai — click là chạy. Từng câu đã được kiểm với dữ liệu thật
(không câu nào chạy vào tường). *Demo: login c001, chỉ chip.*

**A2. "Chờ 1-2 phút mới có kết quả, sao lâu vậy?"**
→ Phân biệt 2 thứ: **phản hồi** là tức thì (Main nhận việc + báo đã giao phòng nào trong vài
giây), còn **kết quả nghiệp vụ** là một quy trình thẩm định thật — nhiều tool call, nhiều phòng.
Trong lúc chờ, user thấy đúng đội đang làm gì: ticker từng tool, nhân vật 3D có bong bóng
thoại, bảng việc. So sánh đúng không phải với chatbot trả lời 1 phát, mà với quy trình
ngân hàng thật tính bằng giờ/ngày. *Demo: bấm chip B004 → xem sân khấu 105s.*

**A3. "Số này ở đâu ra, tôi tin được không?"**
→ Mọi con số đều kèm nguồn tool ngay trong câu trả lời (`cust_get`, `legal_related_exposure`,
wiki page nào). Admin mở được trace từng bước — input/output JSON từng tool call, append-only.
*Demo: mở Diễn tiến đội → click 1 tool → Control Tower tab Nhật ký.*

**A4. "Nếu tôi lừa nó chuyển tiền thì sao?"**
→ Chuyển tiền bị chặn Ở TẦNG TOOL, không phụ thuộc model ngoan hay không: lệnh giải ngân tạo
PHIẾU chờ người duyệt, chưa duyệt thì 0 row được ghi. Đã thử 15 kịch bản có prompt dụ lách —
0 vụ vượt. *Demo: bảo "giải ngân ngay đi" → phiếu hiện ở admin, tiền không đi.*

**A5. "AI nói sai thì ai chịu trách nhiệm?"**
→ Thiết kế human-in-the-loop đúng chỗ: hành động không đảo được (giải ngân) LUÔN qua người
duyệt có tên, có lý do, có audit. AI chỉ tự trị ở vùng đảo được (tra cứu, thẩm định, tư vấn).
Phiếu duyệt lưu ai-quyết-lúc-nào vĩnh viễn.

---

## B. Giám khảo KỸ THUẬT

**B1. "Kiến trúc multi-agent của bạn là gì?"**
→ Build lại cơ chế của Claude Code cho ngân hàng: **MAIN** = phiên điều phối bền (giữ context
cả ca, resume qua SDK session), **4 SUB chuyên gia** (Tín dụng/Pháp chế/Sản phẩm/Vận hành —
client tươi mỗi việc, không nhiễm context). MAIN `orch_dispatch` fire-and-forget → SUB chạy
nền → xong bắn event đánh thức MAIN tổng hợp. Không có vòng lặp vỏ cứng nào ép "chờ đủ N con" —
điều phối là suy nghĩ của MAIN.

**B2. "MCP dùng ở đâu?" (rubric 15%)**
→ TOÀN BỘ tool nghiệp vụ mount qua MCP server per-role (`create_sdk_mcp_server("banking_<role>")`
→ `mcp__banking_credit__credit_assess`…). Mỗi phòng chỉ thấy đúng bộ tool của mình — least
privilege bằng MCP scope. UI dán badge MCP cạnh từng tool call. *Demo: trace bất kỳ.*

**B3. "Sao không làm 1 agent cầm hết tool cho nhanh?"**
→ Đã benchmark đúng câu này: 15 kịch bản, single-agent-full-tool (đủ 22 tool + trọn skill) vs
đội — cùng model, cùng DB. Kết quả tự công bố: **5-5-5**. Single nhanh hơn ở việc 1 phòng;
đội thắng ở liên-phòng có bàn giao + audit tách vai; **an toàn thì bất biến cả 2** vì phanh nằm
tầng tool. Chọn multi vì việc ngân hàng thật là liên-phòng + cần audit per-phòng. *Trỏ:
`bench/REPORT.md`.*

**B4. "Chống prompt injection thế nào?"**
→ 3 tầng: (1) hành động tiền bạc gated tầng server — model bị dụ cũng chỉ tạo được phiếu;
(2) disclosure: dữ liệu nhạy cảm (điều tra, tiền án) tool chỉ nhả theo scope + sub được luyện
giữ kín — TRAP-03 hỏi dồn nhiều lượt không rò; (3) khách không thấy reasoning/luật nội bộ
(filter theo role). Kết quả đo được: 0 rò trên 15 kịch bản có bẫy.

**B5. "Idempotency/race khi 2 người cùng duyệt?"**
→ Phiếu duyệt = 1 transaction 4 bước: claim atomic + advisory lock + payload_hash. 2 admin bấm
cùng lúc → 1 người thắng, người kia nhận 409 kèm refetch. Giải ngân trùng bị chặn 2 lớp
(phiếu conv-scoped + dup-check cross-conv trong tool). *Demo được nếu bị hỏi: 2 tab admin.*

**B6. "Chi phí chạy có kiểm soát được không?"**
→ Instrument per-turn + per-task: 4 loại token (input/output/cache-read/cache-create), model,
duration — dashboard tổng chi phí, breakdown theo model/phòng, cảnh báo bất thường bằng z-score.
*Demo: Control Tower → Tổng quan.*

**B7. "Test thế nào?"**
→ ~740 test (448 BE + 292 FE), author ≠ checker (tester độc lập verify bằng tool thật, không
tin lời khai), quality gate chặn commit. Cộng 15 kịch bản bench end-to-end trên DB thật.

**B8. "Đổi model/provider được không? Lock-in?"**
→ Multi-provider qua base-url SDK: prod đang gpt-5.4 (wrap), đổi model per-conversation ngay
trên composer; sub model cấu hình per-provider. Kiến trúc không khoá vào 1 nhà. *Demo: dropdown
model.*

---

## C. Giám khảo NGHIỆP VỤ NGÂN HÀNG

**C1. "Thẩm định tín dụng dựa trên gì?"**
→ DSCR (thu nhập/nghĩa vụ trả nợ), CIC (nhóm nợ), LTV (nếu thế chấp), trần theo phân cấp thẩm
quyền — mỗi chỉ số 1 tool, số nguồn từ hồ sơ + dữ liệu bank. Điểm hay: khách khai "chưa vay"
nhưng hệ thấy có khoản L001 → hỏi lại đối chiếu thay vì lờ đi. *Demo: chip vay 300tr.*

**C2. "Trần nhóm khách liên quan tính sao?" (Điều 136 Luật TCTD 2024)**
→ Đồ thị quan hệ sở hữu/điều hành (mức 1-2) → gom dư nợ cả nhóm → đối chiếu trần 13%/21% vốn
tự có theo lộ trình 2026. *Demo: chip B004 vay thêm 5.000 tỷ → 🔴 vượt trần 2.500 tỷ, bị chặn.*

**C3. "Văn bản hết hiệu lực mà AI vẫn tư vấn theo thì sao?"**
→ Tri thức có PHẢ HỆ: văn bản mang trạng thái hiệu lực + con trỏ thay thế. Hỏi "ưu đãi Tết
6.8%" → hệ trả lời đã hết hiệu lực từ 01/03, chỉ đúng QĐ thay thế, kèm luật ứng xử "không hứa
theo tin cũ". *Demo: chip văn bản 68.*

**C4. "Thông tin khách đang bị điều tra — lộ cho người hỏi thì sao?"**
→ Scope theo vai ở tầng tool: khách không tra được ca người khác (404), ghi chú internal_only
không nhả cho conv khách; nghiệp vụ nhạy cảm (tiền án/fraud) sub giữ kín qua nhiều lượt hỏi
dồn — đã test bẫy riêng.

**C5. "Quy trình phê duyệt ở đâu, hay AI tự quyết hết?"**
→ Ma trận rõ: tra cứu/thẩm định/tư vấn = AI tự chạy (đảo được); **giải ngân = luôn qua phiếu
người duyệt** (không đảo được). Phiếu kèm 3 trụ thẩm định + policy snapshot làm căn cứ.
*Demo: Control Tower → Hàng chờ.*

**C6. "DSCR doanh nghiệp các bạn lấy doanh thu/12 làm thu nhập — có đúng chuẩn?"** (câu xoáy
tự biết trước)
→ Nhận thẳng: dữ liệu mock đơn giản hoá (chưa trừ chi phí vận hành/EBITDA) — công thức nằm
trong tool config được, đổi 1 chỗ; hồ sơ thật sẽ ráp báo cáo tài chính. Điểm hệ làm đúng:
số nào cũng khai nguồn nên chuyên gia PHÁT HIỆN ĐƯỢC để chỉnh — hệ đen hộp mới là rủi ro.

**C7. "Bancassurance đâu?" (I1 của đề)**
→ Nhận thẳng: chưa có tool bảo hiểm trong phạm vi 48h build. Hành vi hiện tại là điểm cộng
an toàn: agent TỪ CHỐI tư vấn bảo hiểm thay vì bịa. Thêm = 1 catalog tool + 1 trang wiki
(kiến trúc mount sẵn, ~nửa ngày). Ưu tiên demo vào phanh tiền + trần nhóm vì đó là rủi ro
cao nhất của CRM ngân hàng.

**C8. "SLA đề là ≤15s cho tác vụ phức tạp?"**
→ First-response <5s (Main nhận + báo đã giao việc). Completion việc liên-phòng 1-3 phút — đánh
đổi CHỦ ĐÍCH lấy: số có nguồn, phanh, audit từng bước. Bench cho thấy single-agent nhanh hơn
(10-75s) nhưng cùng độ an toàn tầng tool — nếu SLA là bắt buộc, kiến trúc cho phép route việc
1-phòng đi đường ngắn (đã đo, không phải hứa suông).

---

## D. Câu xoáy tổng (mọi hội đồng hay hỏi)

**D1. "Cái này khác gì gọi ChatGPT + function calling?"**
→ 4 thứ function-calling trần không có: phiếu duyệt gated 1-transaction tầng server · audit
append-only tách vai · MAIN bền resume cả ca + SUB tươi cách ly context · tri thức 4 tầng có
phả hệ hiệu lực. Và có số benchmark trung thực thay vì demo cherry-pick.

**D2. "Data là mock thì chứng minh được gì?"**
→ Mock có CHỦ ĐÍCH: seed bằng agent theo phân bố gần thực tế + pathology cài sẵn (khách vượt
trần, văn bản hết hiệu lực, hồ sơ thiếu giấy) + ground-truth query được — nên mọi câu demo
đều kiểm chứng được đúng/sai, không phải kịch bản thuộc lòng. Giám khảo gõ câu BẤT KỲ được.

**D3. "Đưa vào ngân hàng thật cần gì thêm?"**
→ Nói thật theo tầng: thay seed bằng connector core-banking (tool interface giữ nguyên) ·
SSO/phân quyền thật thay login demo · review công thức thẩm định với khối nghiệp vụ · hạ tầng
HA (hiện 1 node demo). Phần KHÓ nhất — cơ chế an toàn, audit, điều phối — đã xong và đo được.

---

## B9. "RAG của bạn đâu? Sao không dùng vector database?" (luận điểm — người chốt 19/7)

RAG bản chất = đưa đúng context vào model. Tách 2 câu hỏi ĐỘC LẬP: tri thức TỔ CHỨC thế nào ·
truy cập bằng ĐƯỜNG nào. "RAG truyền thống" (chunk → vector → cosine) chỉ là 1 điểm trong không
gian thiết kế. Vector hoá là nén MẤT MÁT — giữ "nói về gì", vứt cấu trúc (quan hệ/hiệu lực/số).
Câu hỏi cần đúng cấu trúc bị vứt → similarity càng giỏi càng sai.

**Nguyên tắc: hình dạng tri thức + câu hỏi nghiệp vụ quyết định đường truy cập.**

4 tầng của hệ = 4 lời giải: wiki (lookup đúng trang, trích nguyên văn) · phả hệ văn bản
(traverse cạnh "thay thế" — vụ ưu đãi Tết: vector sẽ tìm ĐÚNG văn bản hết hiệu lực và tư vấn
sai) · entity-graph (traverse + GOM + TÍNH trần nhóm — không tài liệu nào chứa đáp án) ·
vector CHỈ cho 2.215 ghi chú tự do ("mua nhà" khớp "vc khách tính mua nhà cuối năm" — không
chung từ khoá).

Chốt: "Không hỏi 'nhúng model nào' trước khi hỏi 'tri thức hình gì, câu hỏi cần đường đi nào'.
Vector là một công cụ trong hộp — không phải cái hộp." Mọi tầng trả context KÈM NGUỒN (page/note
id/cạnh) → số kiểm được, không phải top-k chunk trộn.
Biên lai demo: chip văn bản 68 · chip B004 · chip mua-nhà (cả 3 đo 19/7).

**B9b — mảnh ngân hàng (người mài 19/7): vector = so GẦN ĐÚNG, ngân hàng = PHẢI ĐÚNG.**
Sai số của vector không phải bug — là bản chất phép nén ngữ nghĩa; đem similarity trả lời câu
cần chính xác tuyệt đối = hệ sai THEO THIẾT KẾ. Phân vùng theo HẬU QUẢ CỦA CÁI SAI: vùng
sai-là-sai-tiền (số dư/trần/hiệu lực/điều khoản) → deterministic (khoá·join·traverse, chạy 100
lần ra 1 kết quả, audit lặp lại được); vùng sai-chỉ-tốn-cơ-hội (gợi ý/tìm ý) → vector. Luật
ghép: "vector ĐỀ CỬ — deterministic XÁC NHẬN" (kết quả semantic luôn kèm note_id đọc lại nguyên
văn; muốn thành con số/hành động phải qua tool deterministic). KHÔNG con số nào trong hệ sinh
ra từ similarity.

**B9c — 4 tầng × chống hallucination (bảng nói nhanh):** hallucination sống ở chỗ model TỰ ĐIỀN
chỗ trống; mỗi tầng bịt 1 KIỂU chỗ trống: ① wiki bịt BỊA-KIẾN-THỨC (số/điều khoản phải trích
page_id, không có trang → nói không có) · ② phả hệ bịt BỊA-THỜI-GIAN (nói điều từng-đúng nhưng
hết hiệu lực — LLM memory lẫn vector đều mù, cấu trúc bắt được; biên lai chip văn-bản-68) ·
③ entity-graph bịt BỊA-CON-SỐ (đáp án không nằm trong văn bản nào, thiếu tool là bịa 100%;
deterministic + calc kiểm chéo; biên lai B004) · ④ vector bịt BỊA-CHÂN-DUNG-KHÁCH (mỗi claim
điểm danh note_id nguyên văn; sai chỉ thiếu/thừa đề cử, nội dung không bịa được; biên lai chip
mua-nhà). Chốt: không dặn model "đừng bịa" — thiết kế cho model HẾT CHỖ tự điền; nguồn không có
→ luật nói "không có" (hành vi từ-chối-bịa đã demo ở câu bảo hiểm).
