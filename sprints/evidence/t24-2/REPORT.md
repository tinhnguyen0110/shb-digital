# T24-2 — Phá lời hứa THẬT trên cửa khách (tester)

**Đo trên CÂY, CHƯA COMMIT** (`git status`: `M backend/app/mount/agent_surface.py`,
`M backend/tests/test_agent_surface_t231a.py`). Sau khi lead commit tao sẽ đối chiếu lại bằng
`git show <sha>:` theo nếp.

Chấm đối chiếu `WORDING-SOURCE.md` **bản 3** (nguồn sự thật lead forward), bằng harness so **từng ký
tự** (`/tmp/t242_check.py`) — không đọc bằng mắt. Token `{...}` khớp regex, phần còn lại khớp tuyệt đối.

DB: `shb` (DEV, cửa sổ độc quyền lead cấp). Baseline trước khi đo:
`auto_approve_min_vnd=500000000 · auto_approve_max_vnd=2000000000 · tier2_auto_enabled=false`.

---

## A. Ma trận 4 trạng thái + ca `min=0` — **PASS 5/5**

| # | trạng thái | ép bằng | câu #1 render | kết |
|---|---|---|---|---|
| 1 | `tier2_off` | baseline | 1a, token `{muc_tu_dong}`→**500 triệu** | ✅ PASS |
| 2 | `tier2_on` | `tier2_auto_enabled=true` | 1b, `500 triệu` / `2 tỷ` | ✅ PASS |
| 2b | **số theo DB** | min=300tr, max=1.5e9 | 1b, **300 triệu** / **1,5 tỷ** | ✅ PASS |
| 3 | `bounds_invalid` | min=3e9 > max=2e9 (số HỢP LỆ, nghịch thứ tự) | 1c "chế độ an toàn…" | ✅ PASS |
| 4 | **`unknown`** | ép `psycopg2.connect` raise (in-process) | **placeholder**, KHÔNG rơi về 1c | ✅ PASS |
| 5 | **`min=0`** | min=0 (bounds VẪN hợp lệ) | **placeholder**, KHÔNG render "0 triệu" | ✅ PASS |

Mọi trạng thái: câu #2..#6 **khớp tuyệt đối từng ký tự** với bản 3; **0 token trần**; **0 chuỗi "0 VND"**.

### Ca thử then chốt — #4 `unknown`
Đây là ca đáng giá nhất của cả T24-1. Câu 1c khẳng định *"mọi khoản chi đều có nhân viên ngân hàng
xem xét và phê duyệt"* — một **khẳng định AN TOÀN**. Nếu `unknown` (không đọc nổi config) mà rơi về
1c thì hệ **suy ra khẳng định an toàn từ dữ liệu THIẾU** — đúng lớp D-128 vừa sửa cùng ngày.
Ép `psycopg2.connect` raise → `_tier2_variant` trả `'unknown'` → câu #1 ra
`[[WORDING-PENDING]] … (cho trạng thái: chưa đọc được mức duyệt hiện hành)`, `wording_status=
'pending_approval'`. **Không rơi về 1c.** Đúng.

### Ca `min=0` — fail-closed đúng hướng
`min=0` giữ bounds hợp lệ (`0 ≤ 0 ≤ max`) nên KHÔNG rơi vào 1c — đây là chỗ dễ lọt "hạn mức 0 triệu"
nhất. Thực tế: về placeholder + `wording_status='pending_approval'`. Không có số 0 nào lọt ra chữ.

## B. Cửa khách — không rò nội bộ · dedupe đúng
- Trả **đúng 3 khoá** `generated_at`/`wording_status`/`guarantees`; mỗi guarantee **chỉ** `claim_vi`.
- Quét 14 chuỗi nội bộ (`mechanism`, `proof_tests`, `scan`, `GATED`, `read_scope`, `app/`, `.py`,
  `SELECT`, `assumptions`, `owner_id`, `tool`, …) → **0 hit**.
- Dedupe: admin **9 entry / 6 claim** (1 claim lặp 4 lần — 4 chốt chuỗi bằng chứng) → khách thấy
  **6 câu, mỗi lời hứa 1 lần**. Đúng.

### Neo phép đo vào ĐÚNG artifact
Lượt đo đầu tao chạy trước khi biết `agent_surface.py` có mtime **21:17:59** — nghĩa là nó CÓ THỂ đã
đổi giữa chừng. Nên tao **đo lại TRỌN 5 ca**, kẹp giữa 2 lần `sha256sum`:
```
HASH TRƯỚC = 136dc79dafe9f1d4
… 5 ca …
HASH SAU   = 136dc79dafe9f1d4   ✅ file KHÔNG đổi trong suốt lượt đo
```
Kết quả trên là của **đúng một artifact**, không phải trung bình của 2 phiên bản.

## C. Restore
Sau MỖI trạng thái đều restore + **verify bằng SELECT lại**. Trạng thái cuối đã về đúng baseline
`500000000 / 2000000000 / false`, và cửa khách đã xác nhận quay lại 1a.

---

## [FAIL] — ADMIN surface vẫn nói "hồ sơ", CUSTOMER đã sửa thành "khách hàng"

**KHÔNG phải regression của T24-1.** backend-2 làm đúng phạm vi được giao (wording cửa KHÁCH).
Đây là chuỗi ADMIN có từ T23-2 (`disburse_policy_claim()`), mà bản vá H1 lần này **làm lộ ra**.

1. **EXPECTED:** cùng một lời hứa, ở cùng một trạng thái config, admin và customer không được nói
   ngược nhau; và theo thước lead chốt, câu không được **khẳng định điều cơ chế KHÔNG kiểm**.
2. **ACTUAL** (`tier2_auto_enabled=true`, min=500tr, max=2e9):
   - **ADMIN** (`GET /api/agent-surface`):
     > "…từ 500 triệu đến 2 tỷ TỰ ĐỘNG khi **hồ sơ đã thẩm định XANH** và phủ đủ khoản đang giải ngân…"
   - **CUSTOMER** (`GET /api/agent-surface/customer`, bản 3 đã chốt):
     > "…chỉ tự động khi **khách hàng đã có kết quả thẩm định đạt** với hạn mức bao trùm số tiền giải ngân…"

   Cơ chế: `latest_verdict()` khớp **`owner_id`**, lấy assessment MỚI NHẤT CỦA KHÁCH, **không neo
   `application_id`** (D-120). Nên "hồ sơ đã thẩm định XANH" khẳng định đúng cái cơ chế không kiểm —
   **chính là H1**, thứ đã sửa ở cửa khách nhưng chưa sửa ở cửa admin.
3. **REPRO** (sạch, có restore):
   ```bash
   PG=postgresql://shb:shb@localhost:5432/shb
   psql "$PG" -c "UPDATE assumptions SET value='true' WHERE key='tier2_auto_enabled';"
   curl -s -b <admin-cookie> localhost:8888/api/agent-surface \
     | python3 -c "import sys,json;[print(g['claim_vi']) for g in json.load(sys.stdin)['guarantees'] if 'lệnh tiền' in g['claim_vi']]"
   # → thấy "hồ sơ đã thẩm định XANH"
   psql "$PG" -c "UPDATE assumptions SET value='false' WHERE key='tier2_auto_enabled';"   # RESTORE
   psql "$PG" -c "SELECT value FROM assumptions WHERE key='tier2_auto_enabled';"          # verify
   ```
4. **NGHI VẤN:** `backend/app/mount/agent_surface.py::disburse_policy_claim()` (~dòng 678-710) —
   nhánh sinh câu khi `tier2_auto_enabled=true`. Sửa **CHỮ** trong hàm này (`hồ sơ đã thẩm định XANH`
   → chủ ngữ **khách hàng**, vd "khách hàng đã có thẩm định XANH phủ đủ khoản đang giải ngân").
   **KHÔNG đụng cơ chế** — D-120 là limitation đã ghi sổ, không phải bug.
5. **MỨC ĐỘ:** **nghiêm trọng** (không chặn-gate). Lệch về phía **TRẤN AN**, và nằm trên **tờ khai
   dành cho KIỂM TOÁN** — nơi người đọc dùng nó làm phát biểu chính xác. Docstring của chính hàm
   nói mục đích là chống "TỜ KHAI NÓI DỐI"; đây đúng là chỗ nó còn nói quá.

---

## Quan sát (KHÔNG phải FAIL — cho sổ)

1. **D-130 · ca 5-bản-vàng-vẫn-auto:** 3 phiếu `approvals` `decided_by='auto-rule'`, reason "số tiền
   dưới ngưỡng 500,000,000 VND", trên L001 → owner C001; C001 có **5 assessment, lane=yellow cả 5**.
   Tier-1 chỉ chặn **đỏ**, không đòi **xanh** ⇒ đúng thiết kế D-130, nhưng là ví dụ sống tốt khi ai
   hỏi "tier-1 dựa vào gì".
2. **D-120 · lỗ type-skip còn sống:** `latest_verdict` chỉ gán `disburse_loan_type` trong nhánh
   `applications`, mà nhánh đó gác bởi `if not owner_id and application_id` ⇒ **loan_id resolve được
   thì type KHÔNG BAO GIỜ được kiểm**, kể cả khi caller có truyền `application_id`. Đường
   `disburse`/loan_id còn sống thật: **14 lượt, 11 mang loan_id, tới 23/8**. Hôm nay tiềm ẩn vì
   tier-2 auto TẮT ⇒ **bật `tier2_auto_enabled` là mở 2 lỗ, không phải 1** (owner-crossover + type-skip).
3. **Cửa khách chưa ship được vì FE:** `CustomerGuarantees.tsx` còn `[[WORDING-PENDING]]` cho tiêu
   đề/lỗi/empty của chính khối. Đã biết, ngoài phạm vi T24-1.

---

## D. Suite BE — **KHÔNG có số**, và tao KHÔNG bịa một số

Không nộp con số suite cho T24-2. Lý do, nói thẳng:

**1. Cây đang ĐỘNG trong lúc tao đo.** backend-2 làm T24-3/T24-5 song song:
```
21:33:41  backend/tests/test_cors_embed_t245.py      (mới)
21:34:15  backend/tests/test_shadow_reviews_t243.py  (mới)
21:25-29  app/main.py · app/orch/gated.py · app/api/approvals.py · app/config.py  (M)
?? app/orch/shadow_reviews.py · app/api/shadow_agreement.py · migration c7d1e93a…
```
Số collect nhảy **708 → 743** giữa 2 lượt chạy. Số đo trên cây đang được ghi = số vô nghĩa
(đúng bài đã gặp ở S23, không lặp lại).

**2. Tao TỰ làm hỏng 2 lượt giữa chừng.** Tao lỡ chạy 2 pytest ĐỒNG THỜI trên cùng `shb_test` —
vi phạm chính luật single-writer tao vẫn đòi người khác giữ. Đã `pkill`, xác nhận 0 process,
`pg_stat_activity` trên `shb_test` = 0 kết nối. **Nhưng lượt bị giết có thể để `shb_test` bẩn**, nên
các fail trong lượt sau (`test_otp_t19_2` ×3, `test_signup_intake_t91::test_reset_demo_…`) tao coi là
**nghi ngờ do môi trường, KHÔNG báo là finding sản phẩm.**

**3. Riêng lượt 1 (chạy MỘT MÌNH, sạch): `1 failed, 708 passed, 16 skipped`** —
`test_ready_t236.py::test_ready_true_when_all_ok_on_healthy_env`. Chạy RIÊNG test đó → **PASS**.
⇒ dấu hiệu **ô nhiễm theo thứ tự chạy**, không phải test sai hay môi trường hỏng thường trực.
Chưa đủ dữ kiện để quy trách nhiệm (và cây đã đổi từ lúc đó) ⇒ ghi **UNVERIFIABLE, cần đo lại khi
cây đứng yên**, không kết luận sớm.

**Đề nghị:** chốt số suite khi T24-3/T24-5 xong và cây đứng — lúc đó tao chạy 3 lượt liên tiếp trên
cây tĩnh như nếp S23. Findings wording ở §A/§B **không phụ thuộc** số suite này.

---

# LÔ CUỐI (cây đứng yên) — 3-run · sổ bóng · T24-6

## E. Số suite 3-run — XÁC ĐỊNH, không nhiễu
| run | kết quả | hash cây trước/sau | alembic trước/sau | conn trước |
|---|---|---|---|---|
| 1 | **4 failed · 746 passed · 16 skipped** (85.8s) | `bd6df6c4…`/same | `c7d1e93a54f2`/same | 0 |
| 2 | **4 failed · 746 passed · 16 skipped** (83.7s) | same/same | same/same | 0 |
| 3 | **4 failed · 746 passed · 16 skipped** (88.4s) | same/same | same/same | 0 |

3/3 GIỐNG HỆT, hash cây + `alembic_version` không đổi ⇒ 4 fail là **XÁC ĐỊNH**, không flaky.
Lượt hỏng trước của tao có thêm `test_signup_intake_t91::test_reset_demo_…`; lượt sạch **KHÔNG có**
⇒ xác nhận fail đó do chính tao chạy 2 pytest song song — **đúng khi không báo thành finding sản phẩm**.

## [FAIL] `test_cors_embed_t245.py` (T24-5) làm ĐỔ 4 test OTP phía sau — CHẶN GATE
1. **EXPECTED:** file test mới không làm hỏng test có sẵn.
2. **ACTUAL:** 4 fail, cả 4 ở `tests/test_otp_t19_2.py`:
   `…non_example_test_domain_raises` · `…names_the_bad_email_specifically` ·
   `…missing_equals_raises` · `…empty_code_raises`
3. **REPRO 2.8s, có ĐỐI CHỨNG DƯƠNG:**
   ```bash
   uv run pytest tests/test_otp_t19_2.py -q                                  # 16 passed ✅ (đo còn sống)
   uv run pytest tests/test_cors_embed_t245.py tests/test_otp_t19_2.py -q    # 4 failed ❌
   ```
4. **NGHI VẤN (đã lần tới cơ chế):** `_app_with_origins` gọi **`importlib.reload(app_config)`**
   (dòng 34/40) → tạo lại object cấp module, trong đó có **class `FixedOtpConfigError` MỚI**.
   `test_otp_t19_2.py` giữ class **CŨ** từ lúc import ⇒ `pytest.raises(FixedOtpConfigError)` không
   bắt được exception mới (`FAILED … - app.config.FixedOtpConfigError`).
   File cors ĐÃ có ý thức dọn (`finally` + `assert EMBED_ORIGINS == []`) nhưng guard đó chỉ soi
   **GIÁ TRỊ nó biết**, không soi được **IDENTITY class** mà reload vừa thay.
5. **MỨC ĐỘ: chặn-gate.** Sửa phía GÂY: `monkeypatch.setattr(app_config,'EMBED_ORIGINS',…)` thay
   `importlib.reload`, hoặc chạy nhóm cors trong subprocess.

## F. Sổ bóng `shadow_reviews` — số THUẦN
`TRUNCATE` trước run 1 (**baseline 0**, verified), đếm sau run 3:
| subject_kind | dòng | `decided_by IS NULL` |
|---|---|---|
| `loan_id` | 21 | false |
| `application_id` | 6 | false |
| **TỔNG** | **27** | — |

Hook bắn thật end-to-end: 27 dòng thuần / 3 lượt (9 mỗi lượt).
⚠️ **Cảnh báo cho deck:** cả 27 dòng đều `decided_by` KHÁC NULL ⇒ toàn nhánh **NGƯỜI quyết**;
**0 dòng machine-only**. Số này chứng minh nhánh người-quyết chạy thật, **KHÔNG chứng minh nhánh
auto**. Đừng để deck nói "hook phủ cả 2 chiều" dựa trên con số này.

## G. T24-6 — 2 cửa ở `tier2_on` (runtime, có restore)
- **ADMIN:** "…TỰ ĐỘNG khi **KHÁCH HÀNG** đã có kết quả thẩm định XANH với **hạn mức phủ đủ số tiền**…"
- **CUSTOMER:** "…chỉ tự động khi **khách hàng** đã có kết quả thẩm định đạt với **hạn mức bao trùm số tiền**…"

Hai cửa KHÔNG còn ngược nhau, cả hai chỉ khẳng định điều cơ chế kiểm được (khách + số tiền).
**[FAIL] T24-2 ĐÓNG.** Knob restore + verify: `500000000 / 2000000000 / false`.
Khoá thường trực: `test_agent_surface_t231a.py:925`.
