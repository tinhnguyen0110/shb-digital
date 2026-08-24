# Sprint 21 — Plan: PURPOSE-RESOLVER TẤT ĐỊNH (chạy TRƯỚC S20 — xem note thứ tự)

> **Thứ tự chạy ≠ số hiệu**: S21 chạy TRƯỚC S20 (routing). User lệnh "chạy hết task còn lại"
> (24/8) → architect xếp resolver lên đầu vì nó là NÚT THỐNG TRỊ (D-104: một mình nó gây CR-01
> lệch + che 3 vòng đo T18-4 + là lớp lỗi SKILL luật #3 không trị nổi) và vì backlog S18 ("đo
> lại T18-4") bị chặn sau nó. Số 20 đã gắn với routing trong D-102/sổ — không renumber để khỏi
> vỡ tham chiếu.

**Objective:** Biến khâu resolve `purpose_code` của Legal từ ĐỒNG XU (mode A tự-tra-wiki /
B đòi-mã / C hỏi-tự-do / D2 tự-gán-không-nguồn — n=15 điểm đo 24/8) thành CƠ CHẾ: một tool
tất định `purpose_resolve(text)` — cùng input cùng output, mã có NGUỒN, chỉ hỏi người khi
ambiguous THẬT.

**Theme:** Cơ-chế-thay-lời-dặn cho đúng nút đã đo được.

**Baseline test count:** 575 BE / 327 FE (end_sprint_19) — end_sprint ≥.

---

## Vì sao tầng VỎ, không đụng LAB

Tool mới do VỎ viết, mount vào **COMMON server** (`common_tools.py` — vỏ sở hữu, tiền lệ
calc/present/retrieval-mount). KHÔNG sửa `roles/**` (N1): `legal_classify_profile` vẫn nhận
`purpose_code` y nguyên — resolver chỉ SẢN XUẤT code đó một cách tất định thay vì để model
đoán/hỏi. Nudge hành vi qua 2 đường đều vỏ-hợp-lệ: tool description (dữ kiện tầng tool) +
`roles/legal/SKILL.present.md` (file CẠNH vỏ-viết — tiền lệ D-36 credit).

## Tasks

### T21-0 — micro: `reason` nhánh human + tuổi assessment (nợ D-96 "nút cổ chai mù")
- **Assignee:** backend (làm TRƯỚC T21-1 — 30', độc lập)
- **Mô tả:** `verdict.py disburse_decision` hiện trả `reason=None` cho MỌI nhánh human — người
  duyệt nhận phiếu mù. Sửa: mỗi nhánh human trả reason NGẮN có số ("Tầng 3: 2,2 tỷ > trần auto
  2 tỷ" / "Chặn bởi assessment #182 lane=red, thẩm định cho ca 5 tỷ ngày 19/7" / "Verdict không
  phủ đủ: assessment #N cho 300tr, ca này 1,8 tỷ" / "Chưa có thẩm định"). Kèm TUỔI assessment
  trong reason khi có ("— N ngày trước"). `_branch_human` nhét reason vào phiếu (cột note/payload
  hiện có — khảo sát 5' chọn chỗ, KHÔNG migration mới nếu tránh được).
  **Staleness: decide-and-log bản NHẸ** — CHỈ HIỂN THỊ tuổi cho người, KHÔNG chặn theo tuổi
  (chặn-theo-tuổi là khẩu vị rủi ro, vẫn treo chờ user — D-96/D-98 note giữ nguyên).
- **Verification:** unit ~5 case (mỗi nhánh human 1 reason đúng + auto giữ nguyên reason cũ) ·
  1 integration: phiếu pending mang reason đọc được qua GET /api/approvals.

### T21-1 — khảo sát nguồn-sự-thật catalog + build `purpose_resolve`
- **Assignee:** backend (dep T21-0)
- **Mô tả:** File mới `backend/app/orch/purpose_resolver.py` + mount vào COMMON.
- **Logic/Algorithm (architect — implementer KHÔNG tự chế):**
  1. **KHẢO SÁT TRƯỚC (bắt buộc, output vào docstring):** tập `purpose_code` hợp lệ nằm đâu —
     grep LAB `legal.py` (giá trị nào `legal_classify_profile`/`legal_check_compliance` chấp
     nhận) + bảng `restricted_purposes` + trang wiki purpose (C016 từng tự tra ra — tìm đúng
     trang nó đọc). Nguồn-sự-thật = HỢP của các nguồn đó, ghi rõ từng code lấy từ đâu.
  2. `purpose_resolve(conn, text, loan_type=None) -> dict`:
     - Chuẩn hoá: lower + strip + bỏ dấu tiếng Việt (bảng dịch tĩnh, không lib mới).
     - Match tầng 1: text CHÍNH LÀ một code hợp lệ → `{status:'resolved', code, basis:'exact'}`.
     - Match tầng 2: keyword — mỗi code có tập từ-khoá lấy từ CHÍNH catalog (tên/mô tả trong
       DB/wiki) + bảng ALIAS NHỎ vỏ-viết (vd "mua xe"→vehicle_purchase, "học phí"/"du học"→
       education...) — bảng alias là hằng số TĨNH trong file, mỗi dòng comment nguồn gốc,
       KHÔNG sinh động, KHÔNG LLM. Điểm = số keyword khớp; sort tất định (score DESC, code ASC).
     - ĐÚNG 1 candidate vượt ngưỡng → `resolved`. NHIỀU → `{status:'ambiguous',
       candidates:[{code,label,score}...]}`. KHÔNG → `{status:'unknown', candidates: top-3 gần}`.
     - `restricted_purposes` match → kèm `warning` (không chặn — tool compliance của LAB lo phán).
     - MỌI kết quả kèm `basis` (khớp từ nào, nguồn catalog nào) — số có nguồn, audit được.
  3. Tool description PHẢI tự bán đúng chỗ: "Gọi tool này TRƯỚC KHI hỏi người dùng mã mục đích
     vay — chỉ hỏi khi status=ambiguous/unknown, và hỏi bằng candidates kèm theo."
  4. `roles/legal/SKILL.present.md` (file MỚI vỏ-viết, tiền lệ D-36): 2 dòng — purpose_code lấy
     từ purpose_resolve; hỏi người CHỈ khi ambiguous, hỏi MỘT LẦN kèm candidates.
- **Defensive:** text rỗng/None → unknown sạch · text 5000 ký tự → cắt · catalog rỗng (DB thiếu)
  → unknown + warning, KHÔNG nổ · deterministic test: gọi 2 lần cùng input assert bằng nhau.
- **Verification:** unit ≥10: exact · alias đơn ("mua xe máy"→resolved) · ambiguous thật ("mua
  xe + sửa nhà" → 2 candidates) · unknown · restricted-warning · bỏ-dấu ("mua xe máy điện" có
  dấu/không dấu cùng kết quả) · deterministic ×2 · catalog-rỗng. Mount test: tool xuất hiện
  trong COMMON_ALLOWED, sub legal gọi được qua run thật.

### T21-2 — tester: đo mode-shift + đo lại T18-4 (điều kiện xét lại D-103)
- **Assignee:** tester (dep T21-1, lease sau khi backend xong)
- **Verification:**
  (a) **Mode batch n=6** — protocol round-3 T18-4 (brief tên+id+tiền+mục-đích-đơn-rõ, khách
  mới): đếm mode mới `R` (gọi purpose_resolve rồi đi tiếp). ĐẠT ⟺ **≥4/6 tới
  `legal_classify_profile` không hỏi người** VÀ **0 ca D2** (tự gán không nguồn — mọi
  purpose_code trong audit phải truy được về output purpose_resolve hoặc lời người dùng).
  (b) **T18-4 đo lại 1 ROUND duy nhất (3 mẫu)** trên các ca (a) đã tới classify: Legal dẫn đúng
  DSCR đặc trưng X/3 (thang cũ D-103: 3/3 đạt · 2/3 đạt-ghi-chú · ≤1/3 khối case_findings cần
  đổi cách trình bày). KHÔNG vòng thêm — luật cũ giữ.
  (c) 1 ca ambiguous cố ý ("mua xe và sửa nhà") → Legal hỏi người MỘT LẦN kèm candidates từ tool.

## Ranh giới cứng
- ❌ KHÔNG sửa `roles/*/functions.py`, `roles/*/SKILL.md` gốc (file CẠNH .present.md được — D-36).
- ❌ KHÔNG LLM/embedding trong resolver — tất định thuần (vector đề cử–deterministic xác nhận
  KHÔNG áp ở đây: đây là vùng sai-là-sai-tiền, B9b).
- ❌ KHÔNG chặn-theo-tuổi assessment (T21-0 chỉ HIỂN THỊ — khẩu vị rủi ro vẫn chờ user).
- ❌ KHÔNG đổi `_case_findings_block` trong sprint này (đo (b) trước, sửa sau nếu ≤1/3).

<!-- Kickoff append dưới. -->

## Kickoff — 2026-08-24 (cùng ngày viết — user lệnh "chạy hết", drift 0)

**Final task list:** T21-0 → T21-1 → backend-2 · T21-2 → tester · (song song, ngoài sprint:
FE micro-task quirk modal — dispatch riêng).
**Thứ tự lease `:8888` (D-107):** backend-2 cầm khi build; tester cầm khi đo — bàn giao qua
architect như luật.
