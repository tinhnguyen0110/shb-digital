# WORKFLOW ĐÃ ĐI QUA — bản ghi các giai đoạn (nháp sau batch ①②, 10/7/2026)

> Mục đích phiên là TÌM WORKFLOW (không phải tìm đáp án) — đây là bản ghi quy trình đã
> chạy thật + luật rút ra tại mỗi bước, làm nền discuss. Chốt xong sẽ thành khuôn
> `missions/_template/`. Biên lai: mission bank-crm-danang, batch ①② (10 câu PASS).

## GIAI ĐOẠN 0 — NỀN (làm 1 lần / mission)

| Bước | Việc | Luật rút ra |
|---|---|---|
| 0.1 | **SOURCES.md**: bối cảnh nghiệp vụ dạng onboarding người-mới (việc là gì, khách là ai, vì sao có từng nhóm câu hỏi) + tự EXPLORE nguồn BTC (gọi thật lấy example, mục đích từng API) + overview data (phân bố, trap, null) | Pair 2 chiều: cả lead lẫn main cùng nhìn kho đồ; "coi như ĐÃ CÓ ĐỦ" — chưa có thì mock đoán-tỷ-lệ-cao + seed gần phân bố, không có mục "chờ" |
| 0.2 | **Question bank**: 3 nguồn — persona teammate sống lâu (RM-Hanh, spawn có name, luật SendMessage) + lead (trực giác + trap) + main (bảng nhịp-ngày A-F). QA-OVERVIEW = câu hỏi + CÂU TRẢ LỜI ĐỀ XUẤT → suy ngược danh sách tool cần viết | Đi từ CÂU HỎI xuống data, tool là tên đặt sau; expected = HÌNH DẠNG câu trả lời tốt, verdict chấm HÀNH VI không khớp số (expected viết trước khi nhìn data là giả thuyết) |
| 0.3 | Chia **BATCH NHỎ theo nhịp ngày** (4-6 câu/batch) | Attention người cũng chia tỷ lệ — tối ưu 1 cụm/thời điểm; small-wins giữ nhịp |

## GIAI ĐOẠN 1 — CHUẨN HÌNH DẠNG TOOL (1 lần, dùng cho MỌI tool mọi mission)

| Bước | Việc | Chốt |
|---|---|---|
| 1.1 | Luật **NGÔN NGỮ AGENT**: input có schema chở nghĩa → giữ chuẩn coding; OUTPUT trần → tự chở nghĩa (key ghi nghĩa theo `language:` của mission, value khó thì diễn giải). Một nguồn 2 bản render: serialize (toollog/máy chấm) vs ngôn-ngữ-agent (context) | tool = MÁY BƠM CONTEXT ĐÚNG; model không tính — mọi số là output của function |
| 1.2 | **Thí nghiệm format**: mẫu → lead nắn TRƯỚC → 3 hình × 3 tầng model × 2 con, mỗi con MỘT format mù, 8 câu chấm MÁY (đáp án từ DB) | JSON mapping chọn lọc thắng 42/42; đo hành-vi ≠ hỏi ý-kiến (preference ≠ performance); model yếu phơi lỗi model mạnh che |
| 1.3 | Luật kèm | server đếm/ngưỡng/lọc (Haiku 6/6 sai đếm không tự biết) · giá trị bất thường viết CHỮ NỔI · 1 chữ phủ định 1 nghĩa · hint 2 loại (động if-có-chuyện; tĩnh về schema/description) · limit theo DEMAND câu hỏi điển hình, không theo capacity |

## GIAI ĐOẠN 2 — VÒNG BATCH (lặp mỗi batch; đã chạy 2 vòng)

```
(a) thiếu data? → seed cast/bảng + VALIDATOR ground-truth (7/7 PASS mới đi tiếp)
(b) tool mới?  → trình SPEC HÌNH DẠNG (param→output mẫu→hint-rule) → lead nắn → build
(c) DOER thi   → teammate CÓ NAME, lead giám sát + vặn qua relay, advisor TẮT,
                 từng câu: nộp FILE + SendMessage về, số-từ-tool/rỗng-nói-rỗng
(d) chấm       → bằng ARTIFACT (trace ↔ DB), không tin lời kể; verdict LEAD
(e) phỏng vấn ngược nhân chứng (bộ 5 câu: đủ? thừa? khó hiểu? thiếu? phải-xử-tay?)
                 → ghi TOOL-GAP kèm nhãn ngưỡng tin (1 con + vết = probe)
(f) quyết vá   → án RẺ + GENERIC: vá theo LÔ ở RANH GIỚI batch (không vá giữa batch)
                 tool mới: CHỜ ≥2 nhân chứng — build cho-đủ-bộ = dựng mù kiểu mới
(g) tích luỹ   → mảnh SKILL round-0 ghi vào QA-LOG (đã có 10 mảnh sau 2 batch)
```

## META-LUẬT rút từ 2 batch

1. **Pha scaffold: 1 epoch = train TOOL** (gradient dồn vào tool vì skill chưa chưng, loss
   đang định hình). Tín hiệu chuyển pha: phỏng vấn hết lộ pain mới → tool converged →
   chưng SKILL round-0 → epoch chuyển sang train skill.
2. **n=1 + mắt lead = đủ cho scaffold, KHÔNG phải chứng chỉ** — tin theo tầng: artifact
   verify được > lời khai 1 con > cảm nhận. N con theo MỤC ĐÍCH: smoke 1 con chuỗi ·
   chấm skill 1 con/item · fix đắt 2-3 con hội tụ.
3. **Trial-and-error: init xấu được, THƯỚC ĐO phải sạch** (expected + verdict + đáp án
   máy chấm); agent trắng free nên cứ ra kết quả rồi tối ưu.
4. **Đo trên đúng model đích** — floor mới là giá bán; advisor/trợ lực phải TẮT khi đo.
5. Teammate: spawn background + name, trả lời qua SendMessage(to:"team-lead"), nộp FILE
   (luật #8 README).
6. **RANH TEAMMATE vs SDK (lead chốt 10/7, sau phản biện 2 vòng): phân theo ĐỨNG PHÍA NÀO
   CỦA THƯỚC ĐO.** Bên CẦM thước (persona user-giả RM-Hanh, con audit, phản biện — trò
   chuyện & phán, không ai đo chúng) → teammate. Bên BỊ ĐO (HỌC SINH/DOER — đối tượng
   train) → SDK session: harness cùng họ production, trace MÁY từng call (hết tự khai),
   đo token/latency, không trợ lực ẩn, conversation vào DB (lead xem UI, interrupt/xen
   bất cứ lúc nào — API có sẵn, không phải build). SDK cũ không chết vì bản chất —
   chết vì BUILD SAI (ôm cả vòng score/gate tự động thành pipeline mù); lần này SDK
   CHỈ là executor+logger, buồng lái vẫn người + main.

7. **VERIFY SIDE-EFFECT PHẢI BẤM THẬT** (rút từ phiên FE testlab 11/7): "verified browser"
   mà chỉ nhìn RENDER là chưa verify — 5/5 bug thật của phiên đều chỉ lòi khi BẤM HÀNH ĐỘNG
   có side-effect (Send batch, Xoá, sửa). Checklist chấm UI: mỗi nút ghi-sổ phải bấm ≥1 lần
   thật + đối chiếu sổ, không nhận screenshot tĩnh làm bằng chứng.

8. **CẤM DIALOG NATIVE trong dev-tool đa người** (cùng phiên): window.confirm/alert chặn cứng
   renderer — đơ với automation/agent-điều-khiển-browser, kẹt cả tab người khác đang nhìn.
   Confirm = inline 2-step (bấm 1 → nút đỏ "Chắc chưa?" → timeout tự hoàn).

9. **GATE 2 THANG — chống overfit-floor** (sếp nêu 11/7): floor (haiku) là KÍNH LÚP tìm lỗi
   contract (rẻ, vấp nhiều → thấy sớm), KHÔNG phải target thiết kế. Mọi edit tool/skill trước
   khi nhận phải chạy CẶP floor+target CÙNG version; mốc lớn +1 nhà ngoài (glm/gpt). Edit chỉ
   cứu floor mà target tụt = reject. Vá hợp lệ = sửa CONTRACT (cả nhà cùng lên — biên lai:
   sonnet cũng dính SAI_FIELDS/tự-trừ-170tr y hệt haiku); vá ĐỘC = chiều quirk floor (đơn giản
   hoá quá mức, cầm-tay từng bước, đẻ luật cho gibberish) — floor-noise chỉ ghi nhận, không đẻ luật.

10. **PHÂN QUYỀN NGANG VAI** (sếp chốt 11/7): orchestrator và người GẦN NGANG VAI, bổ trợ.
   HÀNG CHỜ mặc định orchestrator XỬ (án lệ hình-thức-kiểm, án điểm máy↔người, phán build-queue,
   audit verdict); chỉ đẩy NGƯỜI khi: policy số keyholder (lãi suất/DTI/phí), mốc chất lượng
   nghiệp vụ thuần, hoặc orchestrator tự thấy không đủ thẩm quyền. Mọi phán của orchestrator
   có chữ ký + ngày + lật được — người audit bất cứ lúc nào, không phải duyệt từng cái.

## TRẠNG THÁI SAU BATCH ②

- Tool v2.2: 6 tool sống (T1 T2 T3 T4 + 2 nền) — 10 câu PASS, 0 số bịa, trace sạch
- Sổ: QA-OVERVIEW · QA-LOG ①(rerun)② · TOOL-GAP (2 đề xuất tool chờ nhân chứng 2) ·
  10 mảnh skill round-0 · cast batch2 + validator
- Còn: batch ③ Tư vấn (cần T5 calc_interest + T6 assess_loan + seed policy/biểu phí —
  vùng "model không nhẩm" đầu tiên) · ④ Soạn thảo (write + multi-turn) · ⑤ Cuối việc
  (T8 T9 + seed KPI) · ⑥ Trap F-series · rồi CHƯNG SKILL round-0 → định nghĩa bộ máy train

## Meta-luật 11 — GATE REFACTOR (12/7, án feedback.py thiếu _now)
Read-only regression (byte-compare, route-diff, dry-run) KHÔNG phủ WRITE path — add_feedback/
add_grade/add_comment chỉ chạy khi thi thật. Gate mỗi lô refactor: pyflakes (bắt undefined-name
0 đồng) + 1 phiên thi-thật bật phiếu. Kèm 2 luật git đa-agent cùng repo: add/commit SCOPED PATH
tường minh + kiểm HEAD/index là của mình trước mọi commit/amend.
