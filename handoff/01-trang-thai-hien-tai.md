# 01 — TRẠNG THÁI HIỆN TẠI (cập nhật 24/8/2026, ~15:45)

## Số liệu tự chạy được, không phải lời khai

```
BE   : 634 passed, 14 skipped, 1 FAILED*   (từ backend/: TEST_DATABASE_URL=postgresql://shb:shb@localhost:5432/shb_test uv run pytest -q)
FE   : 348 passed                          (từ frontend/: npm run test -- --run)
Lint : ruff check . → All checks passed
LAB  : 17/17 khoá đồng bộ, 0 skip (5 role, 4 nhóm khoá: credit+legal byte-identical · products/operations/_retrieval AST-identical). Lệnh tái tạo: `uv run pytest tests/test_hotfix_f2_f3.py tests/test_products_ops_port_t123.py tests/test_lab_sync_lock_legal_retrieval.py -q` (số 20 cũ là của cây test S22 — đã stale, sửa 25/8)
Git  : HEAD cfcf10c · S22 đã push private · origin push KHOÁ từ 19/7
Sổ   : DECISIONS D-1 → D-119
```

*`test_patch_rename_title` — **PASS khi chạy riêng, FAIL trong full suite** → chữ ký phụ thuộc
thứ tự / rò trạng thái, KHÔNG phải regression hành vi. Lưu ý: lead chạy lúc backend-2 đang sửa
dở T23-1a (cây bẩn), nên phép đo có thể bẩn. **Đã báo architect kiểm lại khi cây sạch.** Nếu
vẫn đỏ thì bịt sớm — loại này về sau bị đọc thành "flaky, chạy lại là xanh" rồi che mất lỗi thật.

## Hạ tầng đang chạy

| Thứ | Ở đâu | Ghi chú |
|---|---|---|
| BE | `:8888`, uvicorn `--reload` | **CANONICAL DUY NHẤT**, cấm mọc port. Ranh giới "live" là **cú SAVE FILE**, không phải commit (D-107) |
| FE dev | `:5555` `--strictPort` | Dựng lại 24/8 với `vite.config.ts` MỚI (mặc định `:8888`, mock TẮT) |
| DB | Postgres 15 container `shb-digital-db-1`, db `shb` | Data nghiệp vụ + render + audit CÙNG 1 DB |
| DB test | `shb_test` | **Cấm 2 người chạy full suite cùng lúc** — đã có án đua DB |
| m1 on-prem | `http://100.101.124.18:11434` (tailnet) | Ollama, 4 model. **INERT** — `role_models` đang comment |

## Đội hình

| Vai | Trạng thái | Ghi chú |
|---|---|---|
| **team-lead** | session chính | Điều phối. KHÔNG code, KHÔNG đụng git |
| **architect** | pane, **spawn MỚI 24/8 ~06:52** | Người commit DUY NHẤT. Bản cũ bị tắt sau chuỗi ~12 lần API 529 kéo dài 1.5h |
| **backend-2** | pane | |
| **frontend** | pane | |
| **tester** | pane, spawn 24/8 ~01:20 | MỘT con sống trọn sprint. Chỉ nhận lệnh đo từ **architect** (D-106) |

## Việc đang chạy

### S22 — ĐÃ ĐÓNG (5 commit, đã push private)
```
cfcf10c docs(sprint-23): KICKOFF — lead duyệt cắt 4/3 + hợp đồng API contract-first
bcc21b3 docs(handoff): hồ sơ bàn giao phiên team-lead 23-24/8
17f1243 docs(sprint-22): đóng nghi vấn "lệch số run spot-rerun S17" — số ghi ĐÚNG
6f83f7d docs(sprint-22): ĐÓNG sprint — end_sprint_22 + CURRENT + vá cwd cho lệnh đo LOC
51e632b feat(sprint-22): T22-4 default cấu hình FE hết là bẫy
26c837e feat(sprint-22): T22-5 khoá máy drift prompt↔SCHEMAS + T22-3 + D-113→D-119
8077a48 docs(sprint-22): T22-1 bench/README + T22-2 ROADMAP + plan S22
```
**Deliverable thật của S22 không phải 3 chỗ sửa chữ — là CƠ CHẾ ĐỌC LẠI.** Cả ba drift cùng
một hình dạng: người phát hiện đúng → ghi vào file → **không cơ chế nào đọc lại**.
`bench/README.md` báo đúng lỗi `income_override` **từ 19/7 và nằm im hơn một tháng**.

**Ngoại lệ ký mới: đúng 1** — `useWorkspaceController.ts` 444 LOC, vượt ngưỡng mềm 440 đúng 1%,
là **nợ CŨ lộ ra khi lần đầu áp một cái thước ĐÚNG**. Sổ ngoại lệ không dài thêm vì lỗi mới.

### S23 — ĐANG CHẠY (kickoff `cfcf10c`)
**Cắt 4/3** — S23 nhận 4 món, 3 món còn lại sang S24 (lý do ở `03-pr9-danh-gia.md`).

| Task | Trạng thái |
|---|---|
| **T23-1a** BE tờ khai quyền (`GET /api/agent-surface`) | backend-2 nộp, đang **vòng review thứ 3** |
| **T23-1a-fe** 2 bề mặt hiển thị | frontend nộp — 12 test mới, FE 348, verify browser thật |
| **T23-1a-verify** | tester nhận dispatch: **THỬ BÁC BỎ 5 lời hứa**, không kiểm bảng |
| T23-1b nhật ký BỊ CHẶN · T23-2 ngưỡng → DB · T23-4 audit dạng câu chuyện | chưa khởi động |

**Ba lỗi đã bắt được trong T23-1a — đều là loại chỉ lộ khi hai đầu ráp vào nhau:**
1. **Hai chỗ "im lặng thành sạch"** — không đọc được thì phải nói *không đọc được*; trả rỗng
   thì người xem đọc thành *không có gì để lo*. Trên bảng chứng minh ranh giới an toàn, đây là
   kiểu nói dối nguy hiểm nhất.
2. **Thiếu 2 trường máy-đọc** (`tables_known`/`tables_complete`) — architect tự nhận **lỗi spec
   của chính nó**: không có 2 trường đó thì mặt hiển thị buộc phải đoán từ chữ nghĩa, và đoán
   sai theo hướng trấn an.
3. **TỜ KHAI BỎ SÓT CẢ MỘT TOOLPACK (`_retrieval`)** — nếu chỉ dựng bảng để trưng bày thì đã đi
   trình một tờ khai THIẾU. Chính cơ chế "phải khai MẪU SỐ của chính nó" làm chỗ sót này lộ ra.

## Việc CHỜ NGƯỜI

| Việc | Chờ ai | Ghi chú |
|---|---|---|
| **Plan S23** | architect nộp → lead duyệt | Nội dung đã chốt, xem `03-pr9-danh-gia.md` |
| Bật `role_models` cho demo | **user** | Đánh đổi: on-prem 234s vs cloud 84s cho vai legal; bật thì bench baseline hết so sánh được |
| 3 file untracked (`demo/*.mp4` ~11MB, `frontend/vercel.json`) | **user** | mp4 vào git là vĩnh viễn. `vercel.json` rewrite `/api/*` → `digital.tinhdev.com` = hạ tầng deploy thật đang ngoài git |
| LaunchAgent trên máy m1 | **user** | Config `OLLAMA_CONTEXT_LENGTH` hiện chạy TAY, **mất khi m1 reboot** |
| staleness-CHẶN (tuổi assessment chặn auto) | **user** | Khẩu vị rủi ro, không phải kỹ thuật |
| Hai sổ `loans` vs `applications` không nối (D-97) | **user** | Re-architecture |

**Đã đóng theo lệnh user, đừng nêu lại:** `.claude/` + `CLAUDE.md` ngoài git — user bảo bỏ qua.

## Waiver còn mở

| Mục | Điều kiện xét lại |
|---|---|
| Rate-limit OTP chỉ theo EMAIL (không per-IP) | có SMTP thật/public |
| `OTP_LOG_FALLBACK=1` đang BẬT trên lab | có mail service |
| Debris `otp_challenges` + user test | dọn nếu cần demo sạch |
| Debris assessment C9xx (#230/#231/#232/#235) | C9xx ngoài vùng reset tự động |
| `store.py` 599 · `main_session.py` 468 · `gated.py` 426 LOC | refactor = task riêng |
| `mock.ts` 585 · `useWorkspaceController.ts` 444 LOC | **chưa có waiver** — bất đối xứng BE/FE, architect đang xử |
| `cost_usd` provider ngoài = ước tính | có bảng giá provider thật |
| `orch.promptsize` `.info()` bị root logger nuốt | khi cấu hình logging tập trung |
