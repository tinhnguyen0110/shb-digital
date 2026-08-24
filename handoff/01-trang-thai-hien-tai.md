# 01 — TRẠNG THÁI HIỆN TẠI (chốt 24/8/2026, ~14:40)

## Số liệu tự chạy được, không phải lời khai

```
BE   : 622 passed, 14 skipped        (cd backend && TEST_DATABASE_URL=postgresql://shb:shb@localhost:5432/shb_test uv run pytest -q)
FE   : 336 passed                    (cd frontend && npm run test -- --run)
Lint : ruff check . → All checks passed · ruff format --check → sạch
LAB  : 20/20 khoá đồng bộ (credit + legal byte-identical · products/operations/_retrieval AST-identical)
Git  : HEAD 26c837e = private/master · origin push KHOÁ từ 19/7
Sổ   : DECISIONS D-1 → D-119
```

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

**S22 — dọn nợ tài liệu/cấu hình** (không dính PR#9):
- T22-1 bench/README hạ 3 caveat đã chết · T22-2 bù ROADMAP S12/S14→S21 — **đã commit `8077a48`**
- T22-3 sửa `income_override` → `income_override_vnd` · T22-5 khoá máy chống lệch prompt↔SCHEMAS — **đã commit `26c837e`**
- T22-4 `vite.config.ts` mặc định `:8888` + mock TẮT mặc định — PASS review
- T22-6 thước LOC §C — tester bắt FAIL (lệnh chạy ra RỖNG), architect đã sửa, chờ verify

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
