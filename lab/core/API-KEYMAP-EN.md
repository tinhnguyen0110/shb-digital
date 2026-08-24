# API-KEYMAP-EN.md — L7 cutover response-key + tag VN→English

> Sếp nắn 12/7: ngôn-ngữ-agent CHỈ cho tool MCP (name/schema/output theo mission language) +
> tool-server error envelope. **API response keys + tag values = core concept code-facing → English.**
> BE-1 xuất bảng này TRƯỚC → team-lead duyệt → FE-1 áp theo → cutover CÙNG 1 NHỊP restart.
> **CHƯA thi công** — chờ duyệt (L7 đổi contract).

Phân loại **theo CONSUMER per-occurrence** (advisor 12/7), KHÔNG per-string: cùng 1 literal có
thể vừa FE-facing vừa agent/DB. Check quyết định mỗi key: có bị `x["key"]` subscript trong core
HOẶC `json.dumps` vào bảng (grades.goi_cham / feedback.data) không → nếu có = KHÔNG free rename.

---

## MỤC 1 — RENAME tại BIÊN API (FE-facing, KHÔNG subscript-core, KHÔNG serialize-DB) → ĐỔI

Đây là key CHỈ sinh ở return của endpoint, FE đọc. FE-1 đối chiếu `testlab/src/api.ts` để chốt
tập cuối (nguồn FE-facing chuẩn là api.ts, backend chỉ cho candidate).

| Key VN (cũ) | English (mới) | Endpoint tiêu biểu |
|---|---|---|
| `bài_chấm` | `graded` | GET /missions/{m}/grades |
| `kết_quả` | `results` | POST /autograde |
| `phiên_chấm` | `grading_session` | POST /cham · /autograde |
| `phiếu` | `feedbacks` | GET /missions/{m}/feedback |
| `tổng_hợp` | `aggregate` | GET /feedback/aggregate |
| `bảng_đếm` | `counts` | GET /feedback/aggregate |
| `tổng_phiếu` | `total_feedbacks` | GET /feedback/aggregate |
| `đọc_thế_nào` | `how_to_read` | GET /feedback/aggregate |
| `bài` | `session_id` | POST /cham |
| `câu_hỏi` | `question` | GET /grades/{sid} |
| `đáp_cuối` | `final_answer` | GET /grades/{sid} |
| `verdict_sổ` | `verdict_ledger` | GET /grades/{sid} |
| `chấm_máy` | `machine_grade` | GET /grades/{sid} |
| `phiếu_học_sinh` | `student_feedback` | GET /grades/{sid} |
| `lượt_mới_nhất` | `latest` | grade_get |
| `các_lượt` | `all_grades` | grade_get |
| `máy_hỏi_giáo_viên` | `asked_grader` | GET /grade-stats |
| `per_câu_model` | `per_question_model` | GET /grade-stats |
| `tổng_bài_máy_chấm` | `total_machine_graded` | GET /grade-stats |
| `chưa_chấm` | `ungraded` | GET /grade-stats (per_model) |
| `số_bài` | `count` | teacher tool result |
| `danh_sách` | `list` | teacher tool result (xem_danh_sach_bai) |
| `án_lệ` | `precedent` | POST /rubric/precedent |
| `thống kê` | `stats` | GET /tools/{t}/calls |
| `chưa từng gọi` | `never_called` | GET /missions/{m}/tools |
| `gọi thế nào` | `how_to_call` | GET /tools (⚠ xem MỤC 2 — cũng ở tool-server) |
| `lỗi_theo_loại` | `errors_by_type` | GET /missions/{m}/stats |
| `chưa có phiếu` / `đã có phiếu` / `tổng session` | `missing_feedback`/`has_feedback`/`total_sessions` | feedback coverage |

**Error envelope API (FE-facing) — ĐỔI ở API runtime, GIỮ ở tool-server (MỤC 2):**
| `lỗi` → `error` · `vì sao` → `reason` · `làm gì tiếp` → `next` | mọi endpoint trả lỗi |

⚠ Ranh tinh: `lỗi/vì sao/làm gì tiếp` xuất hiện CẢ ở API endpoint (FE) LẪN bridge tool-result
(agent, MỤC 2). Cutover phải đổi ĐÚNG occurrence ở `api/routers/*` + `api/app.py`, GIỮ ở
`runtime/bridge.py` (trả cho agent).

---

## GAP FE-1 audit (bổ sung 12/7 — patch cùng L7)
- **`hỏi`/`đáp`** (turn keys /answer + export) → **ĐỔI** `question`/`answer`. Producer
  `store/query.py answer()` + consumer subscript `[-1].get("đáp")` ở `grading.py`+`store/grades.py`
  đổi CÙNG PASS (per-occurrence). → thêm MỤC 1.
- **`mô tả`** (tool meta GET /missions/{m}/tools) → **GIỮ** (MỤC 2): pass-through schema từ
  tool-server = ngôn-ngữ-agent theo mission language, không phải core key.
- **`lỗi` FIELD DATA core-sinh** (tool_calls row, tool_usage count, tool_history stats,
  `lỗi_theo_loại`) → **ĐỔI** `error`/`errors`/`errors_by_type` + mọi subscript nội bộ
  (`c["lỗi"]`→`c["error"]`, frictions, tool_history filter). NHƯNG `r.get("lỗi")` (đọc VALUE
  từ tool-server result object) → **GIỮ** (pass-through agent envelope). → MỤC 1 (key) + MỤC 2 (value).

## MỤC 2 — KEEP (agent-facing hoặc internal-structure) → GIỮ NGUYÊN, kèm lý do

**Agent-facing (tool output / gói chấm scorer LLM đọc — theo mission `language`, KHÔNG phải API):**
| Key | Lý do giữ |
|---|---|
| `answer_key (chân lý từ tool)`, `key_facts đáp nên chứa`, `cờ chạm PHẢI nêu (...)`, `bảng NGUỒN từng số/tên (...)`, `kiểm máy lớp 1`, `cấm` | `build_goi` → scorer LLM đọc. Agent-facing, theo language mission. |
| `lỗi`/`vì sao`/`làm gì tiếp` khi ở `runtime/bridge.py`, `grading/teacher.py` factory, tool-server | Trả cho AGENT như tool_result. Đổi = phá envelope agent đọc. |
| `đã ghi`, `cảm ơn`, `gọi thế nào`, `hồ_sơ` (tool result) | Tool-result ack cho agent. |

**Internal-structure (bị `x["key"]` subscript trong core — đổi = phá consumer đã byte-identical):**
| Key | Consumer nội bộ |
|---|---|
| `tóm`, `đỏ (không nguồn — người soi)`, `số`, `id`, `tên`, `ứng viên`, `nguồn` | **3 nơi cùng đọc** (gap 3 FE-1): (1) core subscript `v["tóm"]["đỏ..."]` ở `_l1_cho_bai`/`build_packet_text` (L3/L4 dựa vào); (2) `build_goi` gói cho scorer LLM; (3) **FE VerifyTab đọc trực tiếp**. Đổi = phải sửa CẢ 3 nơi cùng lúc → GIỮ (rename sau vỡ im lặng nếu sót 1). |
| `đúng_tool`, `câu`, `máy_hỏi`, `loại`, `chi_tiết`, `có_vết`, `nhân_chứng`, `khó_hiểu`, `mức_độ_người_chấm` | subscript trong grader/aggregate/teacher |

→ Nếu muốn đổi các key MỤC 2, phải đổi ĐỒNG THỜI mọi subscript trong core + re-verify byte-identical
(không phải cutover-FE thuần) → KIẾN NGHỊ GIỮ (là internal contract, FE không đọc).

---

## MỤC 3 — QUYẾT ĐỊNH CHO SẾP: key VN đã SERIALIZE vào SỔ (DB) — either/or

`add_grade` làm `json.dumps(result)` → cột `grades.goi_cham`; `feedback.data` cũng chứa key VN.
Các key này **vừa FE-facing (grade_detail trả blob) VỪA đã lưu ĐẦY trong sổ train**:
`lý_do`, `lớp`, `điểm_tham_khảo`, `cờ_chạm_thiếu`, `facts_trúng`, `facts_thiếu`, `độ_tự_tin`,
`hỏi_giáo_viên`, `chuyển_lớp_2`, `đỏ_số_lớn`, `verify_đỏ`, `coverage_key_facts`...

**Đây là SỔ TRAIN — dữ liệu KHÔNG tái tạo được.** 2 lựa chọn:
- **(A) GIỮ nguyên VN** (kiến nghị): các key này là record chấm nội bộ + đã vào ledger. Không đổi
  → 0 rủi ro, 0 migrate. FE hiển thị blob goi_cham chấp nhận key VN (đây là "hồ sơ chấm" chi tiết,
  không phải envelope chính).
- **(B) Đổi EN + backfill-migrate** mọi record cũ (grades.goi_cham + feedback.data JSON): 1 script
  idempotent update từng row. RỦI RO: sổ train sửa hàng loạt, cột goi_cham lồng sâu, dễ sót nhánh.
  Là 1 LÔ RIÊNG (L7b), không gộp cutover-envelope.

→ Sếp chọn A hay B. Mặc định BE-1 làm **A** (envelope-only cutover) trừ khi sếp yêu cầu B.

---

## MỤC 4 — TAG VALUES (sổ) → ĐỔI + MIGRATE (sếp đã chốt)
| Tag cũ | mới | Migrate |
|---|---|---|
| `giao-vien` | `grader` | script update tags JSON trong sessions (idempotent) |
| `cham` | `grading` | (cùng script) |

⚠ Tag subscript nhiều chỗ core: `sids_with_tag(sids,"giao-vien")`, `exclude_tag="giao-vien"`,
`tags=["giao-vien","cham"]`, filter `"giao-vien" in tags`. Cutover phải đổi CẢ code (mọi literal
"giao-vien"/"cham") + migrate sổ CÙNG NHỊP — lệch nhịp = code tìm tag mới trên sổ tag cũ → hỏng.

---

## MỤC 5 — IDENTIFIER VN CÒN SÓT (team-lead gộp vào L7, 12/7)
L5 đã quét gần hết identifier VN. Khảo sát toàn core: **CHỈ CÒN 2 biến local** trong
`grading/grader.py` layer2: `gói` → `packet`, `lệnh` → `command` (L5 bỏ qua — nghi có trong
string). Store/verify/runtime: 0 identifier VN (chúng vốn English identifier + comment VN).
→ Đổi 2 biến này TRONG cùng pass L7, cùng gate literal-set bất biến (đỡ 1 restart riêng — đúng
ý team-lead). Comment craft-history VN vẫn GIỮ.

## THỨ TỰ CUTOVER (sau khi sếp duyệt bảng + chốt A/B)
1. FE-1 nhận bảng MỤC 1 → chuẩn bị patch api.ts + components (chưa merge).
2. BE-1 sửa: MỤC 1 keys (api/routers + app.py, GIỮ bridge) + MỤC 4 tag (code + migrate script).
3. **Cùng 1 nhịp**: BE restart runtime code mới + FE deploy — trong cửa sổ ngắn (2 bên hẹn giờ).
4. Verify: FE bấm thật mọi màn (label đúng) + BE curl mọi endpoint key mới.
5. (nếu sếp chọn B) L7b riêng: migrate goi_cham/feedback.data + re-verify.
