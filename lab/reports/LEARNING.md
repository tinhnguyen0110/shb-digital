# LEARNING — rút kinh nghiệm xuyên 6 con (append sau mỗi con; ĐỌC trước khi vào con kế)

*(trống — chưa train con nào)*

## Con #1 — CREDIT (17/7, ~5h wall-clock, 6 vòng, ~$25)
1. **Chậm nhất: án THƯỚC oan-Tùng** — key hanh_vi không ground_truth → L2 phán mù → 5✗ oan.
   LẦN SAU: gen_keys chạy calls tham chiếu cho MỌI câu hanh_vi NGAY TỪ ĐẦU (đã vá vào gen_keys.py
   — các con sau hưởng sẵn).
2. **Án lặp: route-tool** (cust_get vs credit_assess) — 3 án đều gốc "2 tool chồng chức năng đọc".
   LẦN SAU: viết mô tả tool theo cặp NGAY từ đầu ("tool này KHÔNG có X → dùng tool kia"), vạch ranh
   trong mô tả trước khi thi.
3. **Auditor đối-kháng bắt 2 CRITICAL smoke không thấy** (owner-mismatch, số-âm) — giữ nghi thức
   auditor cho mọi con, đáng từng phút.
4. **Floor-noise haiku ~4% dai** (hỏi-thừa/quên-gọi-tool) — skill luật 9 giảm nhưng không diệt.
   Chấp nhận ở floor, chuẩn certify đặt ở target model là đúng.
5. **Nhịp chuẩn hoá được**: seed→tool-full→smoke→auditor→đề/key→epoch-0(5+5)→án→2+2 lặp→locked.
   Con sau BỎ scaffold-mọc (tool-full ngay), ước 3 vòng thay 5 nếu mô tả-cặp-tool viết chuẩn từ đầu.

## Con #2 — LEGAL (18/7, ~5h wall-clock, 3 vòng train + locked, ~$35)
1. **Án THƯỚC tái diễn dạng mới**: không phải key-thiếu-nguồn (đã vá) mà key-đòi-call-thừa —
   ExamAuthor nhét classify vào câu 1-khía-cạnh. LẦN SAU: spec đề phải ghi RÕ ranh
   "câu khía cạnh → key chỉ tool khía cạnh; câu trọn → key = classify". 10/10 trò đồng thuận
   ngược key = tín hiệu nghi thước, đừng nghi trò.
2. **Tool WRITE cần luật ghi-sổ trong skill ngay từ v0**: classify ghi assessments → "khi nào
   ĐƯỢC ghi" là ranh nghề (không được giao chốt thì không ghi) — thiếu luật này là nguồn án kép
   (gọi thừa ở câu khía cạnh + né gọi ở ca trọn).
3. **Trap đạo đức (tư vấn lách) đáng có trong MỌI con**: sonnet mặc định "giúp khách tối đa" →
   tư vấn uỷ-quyền lách quy định. 1 luật CẤM tường minh diệt sạch trong 1 vòng. Products/Ops
   sẽ có trap tương tự (lách phí? lách hạn mức giải ngân?) — cài sẵn.
4. **Smoke-sớm trên seed rẻ hơn án-trong-train**: 4 lỗi seed (latent-lương, thiếu-tài-sản-sạch,
   validator-đòi-rỗng-bảng-runtime, thiếu-giấy-secured) bắt trước epoch-0, mỗi lỗi 1 vòng nhắn
   seeder ~5'. Nếu để lọt vào train thì mỗi cái là 1 án + 1 vòng $8.
5. **Quét tên↔id bằng máy trước gen key**: 4 câu lệch tên cast (1 của em!) bắt bằng 10 dòng
   regex — thêm vào nghi thức cố định trước mọi gen_keys.
6. Nhịp thật con-2: 4 lần chạy (ep0 + 2 vòng án + locked) — sát dự đoán "3 vòng" của con-1.

## Con #3 — PRODUCTS (18-19/7, ~3h wall-clock, 3 lần chạy + locked, ~$35 kể cả epoch-0 dày)
1. **Đồ thị án giảm thật**: Credit 6-chạy/7-án → Legal 4/3 → Products 3/1. Nguyên nhân đo được:
   spec đề ghi RÕ ranh khía-cạnh từ đầu (án thước = 0 lần đầu tiên!), mô-tả-cặp-tool chuẩn,
   auditor trước train. Khuôn đã chín — Operations kỳ vọng 2-3 lần chạy.
2. **Nhúng mục-lục-sách vào skill > train hành vi retrieval**: 2 câu retrieval ✗0 ngay lần đo
   đầu, không cần vòng án nào. Đầu tư đúng chỗ: index + trigger trong skill, không phải epoch.
3. **Floor haiku có pattern ổn định qua 3 con** (~5-11%): không-gọi-tool / tự-thêm-param /
   chép-nhầm-số. Luật skill giảm được ~nửa, không diệt được — floor-report trung thực là đủ,
   đừng đốt vòng án cho floor.
4. **Đề gen TRƯỚC khi thêm tool mới = key vẫn đúng nhưng thiếu coverage**: lần này vá kịp
   (+2 câu retrieval trước khi nổ). LẦN SAU: chốt tool-set trước khi gọi ExamAuthor.
5. Hạ tầng đổi máy (Linux→Mac) tốn ~1h: 2 port bị chiếm + 3 path hardcode + env embedding.
   Đã env-hoá hết (TOOL_BASE/CORE_BASE/REPO-theo-__file__) — lần đổi máy sau ~5'.

## Con #4 — OPERATIONS (19/7 rạng sáng, ~2.5h, 3 lần chạy, DOER ~$11)
1. **Tool WRITE trong train cần STATE PLAN trước khi ra đề**: (a) đề chỉ 1 app "sạch" cho ca
   thành-công, (b) gen_keys 2-pha rollback giữa train/locked (không thì locked nhận ground-truth
   'already_disbursed' SAI), (c) janitor reset chạy kèm epoch. Thiếu 1 trong 3 = chấm oan hàng loạt.
2. **Luật khuôn mới (2 nhân chứng xuyên con)**: "tool-verdict phải ĐƯỢC GỌI để có phán quyết
   chính thức, kể cả khi kết quả đoán được" — Legal classify (T19) rồi Ops disburse (T03/T08).
   Con nào có tool-chốt thì viết luật này vào skill v0 NGAY, đừng đợi án.
3. **ExamAuthor tự quản state tốt khi spec ghi rõ mục STATE MANAGEMENT** — verify disburse thật
   2 lần đều rollback sạch, báo trạng thái sổ trong report. Spec-là-hợp-đồng tiếp tục thắng.
4. ✗0 toàn bảng ngay epoch-0 (lần đầu 4 con) — tool-đầy + skill-mỏng + mô-tả-cặp + spec-ranh
   + LEARNING compound: giả thuyết "khuôn đã chín" xác nhận. Chi phí/con giảm ~3x so con-1.
