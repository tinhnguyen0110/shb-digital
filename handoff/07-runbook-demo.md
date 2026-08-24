# 07 — Runbook demo (soạn 24/8, từ các sự cố/số đo THẬT trong tuần)

Mọi mục dưới đây đều có biên lai — không mục nào là "phòng xa lý thuyết". Trước giờ diễn
chạy TỪ TRÊN XUỐNG, tick từng ô. Người cầm runbook không cần hiểu code.

## A. Trước giờ diễn (thứ tự bắt buộc)

- [ ] **1. Server BE duy nhất `:8888` — DỰNG KÈM ENV, đừng dựng trần:**
  ```bash
  cd backend && FIXED_OTP_ACCOUNTS='tester@example.test=111111,khach-demo@example.test=222222,admin-demo@example.test=333333' \
    uv run uvicorn app.main:app --port 8888 --reload --timeout-graceful-shutdown 5
  ```
  ⚠️ **Dựng TRẦN (thiếu `FIXED_OTP_ACCOUNTS`) = mọi tài khoản demo `@example.test` chết câm** —
  `/otp/request` trả `otp_channel_unavailable`, và server vẫn `health/ready` XANH nên nhìn như
  lành (blocker THẬT 25/8, mất một vòng điều tra). `config.py` đọc `os.environ` LÚC IMPORT và
  **KHÔNG nạp `.env`** → biến phải nằm ngay trên dòng lệnh này. Nguồn giá trị: `docs/deploy.md:24`.
  `scripts/demo_preflight.py` nay có mục kiểm việc này — chạy nó thay vì tin mắt. Kiểm: `curl localhost:8888/api/health` →
  `{"ok":true}`. Nghi cũ/treo: `pkill -9 -f uvicorn` + `ss -ltnp` soát chủ port RỒI dựng lại
  (án worker mồ côi serve code cũ — 23/8).
- [ ] **2. Probe tổng**: `curl localhost:8888/api/ready` → `ready:true`, 4 thành phần `ok`
  (database/migration/providers/roles). Thành phần nào `degraded` → xử xong mới đi tiếp.
- [ ] **3. Venv có extra embed**: `uv run python -c "import sentence_transformers, pyvi"` chạy êm.
  ⚠️ CẤM `uv sync` TRẦN từ giờ tới hết demo — nó GỠ lib embed (T23-4).
- [ ] **4. HF cache ấm**: model `bkai-foundation-models/vietnamese-bi-encoder` (~518M) phải có
  sẵn trong `~/.cache/huggingface/hub` TRƯỚC khi lên sân khấu — tải live vừa lâu vừa dính
  rate-limit HF (backend-2 đo 24/8).
- [ ] **5. BẤM MỒI semantic search**: sau MỖI lần server restart (kể cả `--reload` tự restart),
  gọi 1 lần `notes_search` bằng ca bank bất kỳ. Lần đầu mỗi process ~9s (nạp model), sau đó
  0.1s. Quên mồi = đơ 9s ngay trước mặt giám khảo (đo 2 nguồn độc lập 24/8).
- [ ] **6. Login TRƯỚC, đừng login trên sân khấu**: OTP rate-limit 15 phút, IN-MEMORY, không
  reset được từ ngoài (tester tự dính 24/8). Mở sẵn các phiên cần diễn (khách + admin) trước
  giờ. Tài khoản demo cố định: domain `@example.test`, OTP theo FIXED_OTP_ACCOUNTS.
- [ ] **7. FE đúng cờ**: `VITE_API_PROXY_TARGET=http://localhost:8888 VITE_USE_MOCK_API=false
  npm run dev -- --port 5555 --strictPort`. `npm run dev` TRẦN = MOCK API + sai port — bẫy đã
  ăn cả team-lead lẫn architect (D-74).
- [ ] **8. Soát knob chính sách đúng kịch bản**: `SELECT key,value FROM assumptions WHERE key IN
  ('auto_approve_min','auto_approve_max_vnd','tier2_auto_enabled')`. Mặc định demo:
  tier2=false. Nếu kịch bản có màn bật tier-2 → bật NGAY TRƯỚC màn đó, TẮT lại ngay sau, và
  nhớ: tờ khai khách/admin tự đổi chữ theo knob — đó là FEATURE để show, đừng để nó "tự đổi"
  ngoài kịch bản.
- [ ] **9. Nếu diễn model on-prem (m1 qua tailnet)**: GHIM ĐÚNG 1 model cả phiên (cold-swap 15GB
  ~110s trông như treo — D-112). m1 reboot gần đây? → soát `num_ctx` còn sống
  (`local-llm/healthcheck.sh <model>`; model đã pin Modelfile thì an toàn). Warm 1 câu trước.

## B. Trong giờ diễn — luật ứng xử

- KHÔNG chạy pytest / `uv sync` / `ruff --fix` / sửa file backend trong cửa sổ demo — "chạy
  test cũng là ghi" (2 án 24/8). Máy demo là cây đông cứng.
- Semantic search: chọn query demo TRÁNH các câu note-mẫu bị seed lặp nguyên văn (76 mẫu/2215
  note) — query khớp đúng mẫu sẽ ra nhiều khách tie điểm giống hệt, trông như lỗi (không phải
  lỗi, là data seed; tester verify deterministic 24/8).
- Giám khảo hỏi "khoản nhỏ tự duyệt căn cứ gì" → trả lời 3 tầng theo Q&A slide (đã sửa 24/8):
  nhỏ = chặn-khi-có-dấu-hiệu-xấu; vừa = MẶC ĐỊNH về người, tự-duyệt-có-điều-kiện là tính năng
  TẮT-mặc-định kèm hạn chế đã khai; lớn = luôn người. Cả 3 ngưỡng là config DB.
- Muốn chứng minh "tờ khai không nói dối được" → mở `/api/agent-surface` trước-sau khi đổi
  knob (màn admin) — chữ đổi theo config sống, có test chống-nói-dối.
- Audit: tra bằng receipt code tại màn "Audit câu chuyện" — GAPS hiện to là CHỦ ĐÍCH (trung
  thực trước thanh tra), đừng chữa cháy "sao nó báo thiếu".

## C. Sự cố nhanh

| Triệu chứng | Xử |
|---|---|
| Server không nhả SSE / treo khi restart | flag graceful-5s đã có trong lệnh chuẩn; ép: `pkill -9 -f uvicorn` + soát `ss -ltnp` rồi dựng lại |
| notes_search đơ ~9s | quên bấm mồi sau restart — mồi lại 1 phát |
| notes_search báo thiếu env | ai đó chạy `uv sync` trần — `uv sync --extra embed` |
| Login báo thử lại sau | dính rate-limit OTP 15' — đợi, hoặc dùng phiên đã mở sẵn |
| FE gọi không ra data thật | quên cờ `VITE_USE_MOCK_API=false` / sai port proxy |
| Test T23-2 đỏ trên máy lạ | `shb_test` chưa `alembic upgrade head` (thiếu row knob) |
| m1 trả lỗi/cắt ngắn sau reboot | `num_ctx` mất theo env server — dùng model đã pin (`ornith-9b-shb`/`qwen3.8-27b-shb`) |
