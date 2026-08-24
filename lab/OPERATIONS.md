# OPERATIONS — sổ tay vận hành vòng train (cho agent MỚI đóng vai orchestrator)

> Mục tiêu: một agent chưa từng ở đây, đọc xong file này + craft/A6 là chạy được trọn một
> vòng train và chưng được án — không cần hỏi lại người tiền nhiệm. Sếp chốt 13/7/2026.
> Nền khái niệm: `craft/A6-an-du-truong-hoc.md` (đọc TRƯỚC). Bản đồ tài sản: HANDOFF-3.

## 0. Mô hình cơ bản (sếp chốt nguyên văn 13/7)

```
tạo đề → N học sinh thi (chung 1 bộ tool+skill vX) → kết quả + phiếu tự khai
  → [L1 máy lọc] → 1 giáo viên tươi chấm 1 bài (kèm phiếu HS) → phiếu chấm
  → người+máy nhìn thống kê → ÁN → cải thiện skill/tool (hoặc thước/key) → LOOP
  → pass hết → ra thêm đề dạng khác HOẶC thi thật nếu đã chắc
```

Vai orchestrator = bậc "chưng án" + điều phối; KHÔNG chấm bài (giáo viên làm).

## 0b. MODE RUN-AHEAD (sếp chốt 13/7 — chế độ mặc định khi train)

Dữ kiện nền: train LLM rẻ + nhanh + mọi thứ ghi sổ có vết + revert được + sếp verify lại
được bất cứ lúc nào → **chi phí làm-sai ≈ 0, chi phí chờ = attention sếp** (tài nguyên đắt
nhất hệ). Vì vậy: KHÔNG block chờ chốt giữa process. Máy chạy thử-sai tới cuối, sếp verify
theo lô rồi pair sửa; mọi phán của máy lật được.

- Gặp điểm rẽ → tự chọn nhánh có lý nhất (phân vân + rẻ → chạy CẢ HAI nhánh đo A/B),
  **ghi DECISION LOG** vào round-notes: điểm rẽ / phương án / chọn gì / vì sao / cách revert.
- Án chưng xong → TỰ THI HÀNH luôn (kể cả thước/key/đề) với nghi thức vết: backup/version
  TRƯỚC khi sửa (commit riêng từng cụm = version tự nhiên), giữ baseline để so 2 thước,
  ghi decision log. Thước đổi giữa chừng → chấm lại baseline như luật cũ.
- **Chỉ block đúng 2 cửa**: (1) thiếu POLICY NGHIỆP VỤ mà lab không có nguồn sự thật
  (biểu lãi, DTI, ranh compliance — thử sai không hội tụ về sự thật; hỏi sếp = xin dữ kiện,
  không phải xin phép) · (2) hành động external/one-way ngoài lab.
- **Bất biến không đổi**: test-locked bất khả xâm phạm (chân verify của sếp); giám thị
  harness không giao trò; mẫu-nhiễm 👤 vẫn đánh dấu.
- Tiêu chí phân loại nhớ lấy: block không phải vì việc "quan trọng" — block vì
  **thử-sai không tự lộ sai**. Sai mà phép đo sau lộ ra → cứ thử.

## 1. Nghi thức nổ máy (mỗi buổi lab — thứ tự bắt buộc; lệnh GENERIC mọi mission)

```bash
cd battle/core
python3 -m cli reanchor <mission>       # đồng hồ MỘT nguồn (idempotent; mission khai world.date_cols)
# tool server của mission (KHÔNG set AS_OF — default today) — lệnh cụ thể: quyển OPERATIONS-mission
python3 -m cli regen-keys <mission>     # key trói vào world → regen sau re-anchor (flags theo config)
PORT=8960 python3 -m api.app            # runtime server
curl -s localhost:8960/health           # ok:true + tool_server ok mới đi tiếp
```

Bỏ qua re-anchor = án đồng-hồ-lệch tái diễn (5/5 học sinh tự-xử-tay ngày 12/7).
Chi tiết per-mission (port, đường chạy tool server, cast, câu điển hình): đọc
`missions/<mission>/OPERATIONS-mission.md` — quyển này (core) chỉ giữ phần đúng với MỌI mission.

## 2. Chạy một vòng

### 2a. Đề
- Chọn câu từ `keys/answer-keys.json` (đề thi thử — có key) hoặc soạn câu mới theo khuôn
  (group / expected / hanh_vi / cam / calls_chuan → regen sinh ground_truth + co_cham; NGƯỜI ký).
- Câu test-locked KHÔNG dùng luyện (chỉ mở khi đo generalization/tốt nghiệp).

### 2b. Thi
```
POST :8960/sessions  {"mission":"bank-crm-danang","question":<nguyên văn>,
                      "model":"haiku|sonnet","author":"<vai>","tags":["vong-<tên>"]}
```
- Mặc định 1 câu × (3 haiku + 3 sonnet) = 6 nhân chứng; câu quan trọng 10+.
- Thả theo đợt 6-12 con (close-on-done tự giải phóng RAM). Theo dõi bằng Monitor poll status,
  KHÔNG sleep chay.
- Phiếu phản hồi tự trigger sau bài (harness làm — đừng nhắc trong đề).

### 2c. Chấm
```
POST :8960/missions/bank-crm-danang/autograde
     {"session_ids":[<FULL id 12 ký tự — id cắt ngắn = 500>], "dry_run":false, "model":"sonnet"}
```
- L1 code lọc ca rõ (author scorer-L1); ca cần phán spawn phiên chấm NHÌN ĐƯỢC (parent=bài,
  tags grader/grading — xem/đối chất trên UI như học sinh).
- Chấm đơn: `POST /sessions/{sid}/grade`. Đối chất giáo viên: `POST /sessions/{grader_sid}/say`.
- Thi thật (câu không key): autograde tự rơi về giáo-viên-tự-tra (cầm tool CRM dựng ground
  truth tươi). Lời giải explore ra = KEY NHÁP → trình sếp ký → nhập kho keys (chưa có đường
  tự động — làm tay, đừng quên).

### 2d. Hai bảng đếm (máy — nhìn trước khi nghĩ)
```
GET /missions/bank-crm-danang/grade-stats        # phổ verdict per câu × model + đếm label
GET /missions/bank-crm-danang/feedback/aggregate # đếm trắc nghiệm phiếu HS + mô tả đáng đọc
```

## 3. CHƯNG ÁN — khuôn 5 bước (việc chính của vai này)

> **Tiên đề (sếp 13/7): "nhìn bảng sổ-điểm-từng-bài là thua."** Đi TỪ THỐNG KÊ XUỐNG,
> không bao giờ từ bài lên — chi phí context phải KHÔNG phụ thuộc số bài (1 triệu bài =
> 10 bài: tầng đếm là SQL 0-token, tầng đọc là MẪU k cố định). Sổ-điểm-từng-bài chỉ tồn
> tại để RÚT MẪU; mọi quyết định đi từ phổ.

1. **Tầng 0 — phổ verdict** (grade-stats?tag=): pass-rate — CÓ vấn đề không? [đếm, 0 token]
2. **Tầng 1 — phổ label × LÁT CẮT** (× câu, × model, × skill-version, × giám khảo, × thời
   gian): lỗi GÌ, dồn Ở LÁT nào? [đếm, 0 token] Gợi ý tầng án: ✗-cùng-gốc-đa-câu = TOOL;
   lệch-model = trần MODEL; label-lặp cùng chỗ = SKILL. Lát per-GIÁM-KHẢO là QC thước:
   giám khảo phân phối verdict lệch hẳn mean → nghi thước/giám khảo hỏng — cũng bằng đếm.
3. **NGHI THƯỚC TRƯỚC khi nghi trò**: trong cụm, đọc 2-3 reason xem có trỏ về key/cờ/packet
   sai không (giám khảo tự khai nghi ngờ = tín hiệu vàng — án cờ-oan do 1 giám khảo đánh hơi).
   Thước sai → dừng, sửa, CHẤM LẠI, quay về tầng 0.
4. **Tầng 2 — RÚT MẪU đọc cơ chế**: k = 3-5 bài đại diện của cụm to nhất (chọn phân tầng,
   không đọc cả lô — k KHÔNG tăng theo N) — xác nhận cơ chế bệnh bằng mắt.
   **Tầng 3 — đối chiếu chéo** phổ phiếu HS (cũng đếm): giám khảo ↔ trò có trỏ CÙNG chỗ?
   Ma trận: giám-khảo-gạch + trò-không-kêu = MÙ (án SKILL) · cả hai cùng chỉ = VƯỚNG
   (án TOOL) · trò kêu + giám khảo không gạch = xét thước hoặc không-án.
5. **Viết án theo khuôn**: `BỆNH <mô tả> · TẦNG <tool|skill|thước|key|đề|model> · NHÂN CHỨNG
   <n bài + n phiếu> · ĐỀ XUẤT <sửa gì> · KỲ VỌNG ĐO LẠI <label nào về 0>` →
   **GHI VÀO SỔ: `POST /missions/{m}/round-notes {tag, note, author}`** (sếp đọc trên UI
   cùng chỗ data — chat chỉ là thông báo; án không nằm trong sổ = án chưa tồn tại) →
   MODE RUN-AHEAD: tự thi hành luôn theo §0b + đo lại, để bảng so cho sếp verify.

Ngưỡng: luật skill mới cần ≥2 nhân chứng độc lập; 1 nhân chứng = ghi nghi án chờ vòng sau.

## 4. Thi hành án (sau khi sếp chốt)

| Tầng | Ai làm (mode run-ahead) | Nghi thức |
|---|---|---|
| TOOL | giao BE-1 (SendMessage, spec + smoke test) hoặc tự sửa | tool mới = restart tool server + regen keys nếu đụng ground_truth |
| SKILL | orchestrator tự sửa | `cp SKILL.md SKILL-r<N>-backup.md` TRƯỚC; đổi header round; luật mới phải có LỐI ĐI không chỉ lệnh cấm |
| THƯỚC/KEY | orchestrator TỰ sửa (§0b) — sếp verify sau | version/backup trước + commit riêng + decision log → regen → CHẤM LẠI bài bị ảnh hưởng (grade row mới đè, row cũ giữ làm vết) |
| ĐỀ | máy tự ra câu mới (§0b) — sếp verify sau | khi pass-hết/không-phân-loại; cùng khuôn key; POLICY SỐ mới thì hỏi sếp (cửa block 1) |
| MODEL | trình sếp quyết (chi phí thật — ngoài lab) | bệnh dai qua ≥2 vòng skill mà chỉ 1 model dính |

Đo lại: thi lại ĐÚNG câu đó cùng số nhân chứng, so label trước/sau. Bảng so chỉ hợp lệ
khi CÙNG thước-version (thước đổi giữa chừng → chấm lại baseline).

## 5. Luật cứng vận hành

- **Thước/key/đề: máy ĐƯỢC tự sửa trong mode run-ahead (§0b)** — bắt buộc version/backup
  trước + commit riêng + decision log + giữ baseline; mọi phán lật được, sếp verify theo lô.
- **Test-locked bất khả xâm phạm** — không luyện, không sửa theo kết quả của nó.
- **Commit scoped path từng cụm, push ngay khi gate xong** (crash 12/7 = mất công chưa push).
- **Ranh ngôn ngữ**: code/data/API English — thứ agent đọc/viết (tool output, skill, packet
  view, labels) tiếng Việt qua map tường minh — UI text tiếng Việt.
- **Subprocess dùng-xong-vứt**: xong close ngay, sổ giữ cli_session_id, cần thì resume
  (transcript CLI sống sót kill -9; grader không rehydrate sau restart — chấm lại rẻ hơn cứu).
- **Teammate**: giao việc qua SendMessage có spec + gate; tin message chéo nhau thì trỏ msg id;
  verify claim của teammate bằng curl/query thật trước khi báo sếp (12/7: "xong" mà /models còn sót).
- **Với sếp**: discuss ≠ build — sếp hỏi thì trả lời + đề xuất, chưa chốt chưa làm; sếp chốt
  rồi thì full-auto tới xong, báo kết quả bằng bảng so.

## 6. Lỗ hổng đã biết (agent mới đừng ngã lại)

- `sessions.skill_version` đang ghi ĐƯỜNG DẪN file (vô dụng) — vòng đo chưa version-lock
  (thước/key/world version chưa ghi vào grades). Fix nằm hàng chờ "registry".
- Test-locked chưa vận hành thật. Nhánh nén-skill-định-kỳ chưa chạy lần nào.
- **KHÔNG restart tool server :8950 khi có phiên đang chạy** (13/7: vá calc_interest giữa lúc
  batch6 thi → 32/48 con error vì tool cụt kết nối; phải thi bù + archive vết). Trước khi
  restart: `curl :8960/health` xem live_sessions rỗng đã. Vá tool xếp hàng chờ RANH BATCH.
- **RESTART = SHIP WORKING TREE, không phải HEAD** (BE-1 13/7): repo chung nhiều agent — restart
  server nạp cả phần CHƯA COMMIT của người khác. Trước restart: `git status` soi phần uncommitted
  là của ai; sau restart đèn STALE (registry) phải xanh + commit cho HEAD khớp process.
- id API phải FULL 12 ký tự. `os._exit` nuốt stdout chưa flush. Field vắng ≠ field thiếu
  (án cờ-oan). 1 record sparse ≠ schema bỏ field (bug FE 12/7).
