# CONTRACT TỐI THIỂU — BỘ MÁY TRAIN

> **Thuật ngữ**: "bài toán" = một mission trong `missions/` (vd Bank CRM Đà Nẵng);
> "item" = một bài/câu cụ thể giao cho agent làm trong vòng train. Không dùng chữ "đề" trần.
>
> Bộ máy train được ĐỊNH NGHĨA MỚI cùng lead ngay trong bài toán đầu (phiên scaffold) — KHÔNG bê
> agent-gym, KHÔNG viết code trước phiên. File này ghi phần BẤT BIẾN mọi hình dạng phải thoả
> + danh sách điểm rẽ 👤 mang vào phiên. Đây là lỗ hổng CỐ Ý: hình dạng mọc từ bài toán.

## Bất biến (mọi phiên bản bộ máy phải thoả)

1. **DOER fresh, 1 con = 1 item = 1 mẫu** (L1 attention); N con/item co giãn 1-3 theo giá fix.
   DOER = model đích production, không hardcode model.
2. **Chấm 2 tầng lấy min**: tier-1 deterministic (compile từ TARGET) + tier-2 LLM bắt buộc
   verify bằng gọi tool thật, không tin text. Scorer không chấm batch.
3. **Tier-1 ↔ tier-2 cãi nhau ≥0.4 → ÁN ĐIỂM 5 bước** (đóng băng, niêm phong, người curl
   ground-truth, sửa đúng tầng, chấm lại + regression). Điểm oan lọt vào editor = gradient
   nhiễm độc.
4. **Edit theo LÔ qua gate strict**: cand > cur, hoà = reject; khiêm tốn với lệch nhỏ trên
   mẫu nhiễu; rejected edit ghi buffer VÀ được replay cho editor (học âm tính — món port
   SkillOpt #2).
5. **Sổ truy được từng bước** (item → rollout → score → edit → gate → version), **HAI SỔ
   train ≠ đo** — pass-rate báo cáo chỉ đọc sổ đo. Mọi con số phải tái tạo được từ sổ.
6. **Phỏng vấn ngược NGAY-SAU-CHẤM vào đúng con vừa thi** (nhân chứng còn sống —
   `../../agent-gym/gym/actors/contracts/interviewer.md` v0.2); con chết → đọc transcript =
   hạng 2, tụt một bậc ngưỡng tin.
7. **Loss: người giữ NỘI DUNG, máy giữ HÌNH THỨC kiểm.** Máy không có quyền ghi TARGET/;
   hiệu chỉnh loss chỉ người, kèm ngày + lý do + case. Chấm-giám-khảo-trước-khi-chấm-thí-sinh.
8. **Hội tụ = ≥2 epoch fresh pass CÙNG-VERSION** (không cần liên tiếp); test-locked dùng làm
   trọng tài thì tính là CHÁY, phải đúc bộ mới. Item fail dai dẳng → sổ ngoại lệ có chữ ký 👤
   + hạn dùng.
9. **Circuit-breaker**: kẹt lặp ~3 lần không tiến triển → dừng gọi người, không loopmaxx.

## Điểm rẽ 👤 — quyết trong phiên scaffold, KHÔNG tự quyết trước

| # | Điểm rẽ | Khuyến nghị mang vào (máy) |
|---|---|---|
| 1 | Sổ sách: jsonl/md trước hay SQLite ngay (linh kiện gym có sẵn) | jsonl trước, SQLite mọc khi bộ máy định hình |
| 2 | SDK lùi về vai pre-test thế nào (certify headless) | giữ đúng vai pre-test như đã chốt 07/7 |
| 3 | REST dual-door cho sổ có cần không | chưa — chỉ khi ≥2 process ghi song song |
| 4 | Sổ hook đợt đầu: hook nào bật từ round-0 | numbers-hook + self-audit đối chiếu log |
| 5 | Đo "lệch nhỏ" gate trên mẫu nhiễu (bao nhiêu là nhiễu) | khoan định số, đo trên bài toán thật vài epoch đầu |
| 6 | Cưỡi SkillOpt engine hay port 3 món vào máy mình | B: port (LR-schedule · rejected-replay · slow/meta) |
| 7 | Quota pathology trong seed (tỷ lệ null/mâu thuẫn/thiếu) | giữ tỷ lệ seed cũ, validator kiểm phân bố |
| 8 | Tool code-first (FastMCP = nguồn, export manifest) hay data-first | code-first — ~6-10 tool, cửa MCP native cho giám khảo |

## Hằng số INIT (tunable, kế thừa n=1 CRM — áp vào đâu xem HANDOFF B4)

item-pass certify 0.85 · target train 0.9 · gate reject bình thường ~45-49% ·
án điểm ≥0.4 · circuit-breaker ~3 · N=1-3 con/item.
