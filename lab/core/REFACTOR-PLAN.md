# REFACTOR-PLAN.md — Backend (BE-1, PHASE 1: phân tích + đề xuất)

> Sếp giao 12/7. **Chỉ phân tích + đề xuất** — không code tới khi team-lead duyệt + điều phối
> phần giao nhau với FE. Deliverable song song: FE-1 nộp `testlab/REFACTOR-PLAN-FE.md`.
>
> **Nguyên tắc tổ chức (advisor chốt):** cả plan xoay quanh **MỤC TIÊU #4 — onboard bài
> toán mới = 0 SỬA CORE**, vì đó là tiêu chí DUY NHẤT nghiệm-thu-được (pass/fail).
> Module-hoá (#1) + phân-biệt-2-loại-function (#2) + English-code (#3) là PHƯƠNG TIỆN phục
> vụ #4 + maintainability, không phải đích tự thân. Câu hỏi kiểm mọi file giữ ở core/:
> *"thả mission Y (non-bank, có thể `language: en`) vào — file này có phải sửa không?"*
> Có → đó là LEAK plan phải xử.

---

## 0. HIỆN TRẠNG (đã đọc toàn bộ, không đoán)

### 0.1 Cấu trúc thật hôm nay
```
battle/
├── configs/            _base_.yaml (hằng số train) · providers.yaml (đa provider)   [CHUNG]
├── core/
│   ├── CONTRACT.md · README.md
│   └── student/        RUNTIME — 8 file, mission-agnostic (phần lớn)                 [CHUNG]
│       ├── server.py   954 dòng — FastAPI, ~50 endpoint (SESSIONS/GRADING/FEEDBACK/TEACHER/TEMPLATES/BATCHES/MISSIONS/EXPORT)
│       ├── trace.py    662 dòng — Trace = sổ SQLite (sessions/events/comments/feedback/batches/grades) + mọi query
│       ├── student.py  163 dòng — StudentSession: 1 phiên SDK sống + _consume vòng nhận message
│       ├── bridge.py   149 dòng — GET /tools → @tool MCP động (contract-một-nguồn) + phiếu HS
│       ├── teacher.py  225 dòng — phiên giáo viên (tool xem_ds/lay_hoso/nop_phieu_cham) + CHAM_MODE/TEACHER_MODE
│       ├── grader.py   247 dòng — L1 code + L2 LLM one-shot (answer key)
│       ├── verify.py   203 dòng — số-đối-chiếu tier-1 (token→nguồn)
│       ├── providers.py 97 dòng — provider registry (base_url/key per-session)
│       └── EVENTS.md · probe_events.py (doc + script phụ)
└── missions/
    ├── _template/      khuôn mở bài toán mới (config.yaml + README)                  [khuôn CHUNG]
    └── bank-crm-danang/   RIÊNG bài toán:                                            [RIÊNG]
        ├── config.yaml (student block + language: vi + user_context)
        ├── BRIEF/SOURCES/scaffold/  (doc)
        ├── tools/       server.py (FastAPI :8950) + functions/ (portfolio/campaign/search/render)
        ├── keys/        answer-keys.json + regen_keys.py
        ├── seed/        crm-S1.db + reanchor.py + seed_cast_batch2.py
        ├── skills/      rm-copilot/SKILL.md + rubric-cham.md
        └── ledger/      trace.db (SỔ máy)
```

### 0.2 Điều ĐÃ ĐÚNG (giữ, không phá)
- **Ranh core↔mission phần lớn đã sạch:** tool nghiệp vụ, seed, keys, skill, config đều nằm
  trong `missions/<m>/`. `core/student/` không import gì mission-specific bằng path cứng —
  nó nhận `mission` làm tham số + đọc `missions/<m>/config.yaml`.
- **Contract-một-nguồn:** tool MCP sinh ĐỘNG từ `GET /tools` của tool-server (bridge.py) —
  KHÔNG có file tool trùng lặp ở core. Thêm tool nghiệp vụ = sửa mission, core tự thấy.
- **2 lớp tool đã tách:** `functions/` (logic thuần, dict-in/out, không SDK) vs vỏ FastAPI
  (tools/server.py). Đúng chuẩn tools/README.
- **Ngôn-ngữ-agent có chủ đích:** output tool + response API tiếng Việt là THIẾT KẾ (sếp
  chốt 10/7), `language:` trong config điều khiển. KHÔNG phải nợ kỹ thuật.

### 0.3 Điều CẦN SỬA — phân 3 nhóm theo tiêu chí #4

| Nhóm | Bản chất | Vi phạm 0-core-edit? |
|---|---|---|
| **A. LEAK domain/language** | grader.py + verify.py nhồi cứng semantics bank + tiếng Việt | **CÓ — nặng nhất, centerpiece** |
| **B. File to khó maintain** | server.py 954 / trace.py 662 dòng, nhiều concern 1 file | Không (thuần cơ học) |
| **C. Naming chưa quy ước** | không nhìn tên biết API-endpoint vs MCP-tool; identifier lẫn Việt-Anh | Không (chất lượng đọc) |

---

## 1. MỤC TIÊU #4 — LEAK AUDIT (trọng tâm plan)

Chạy câu hỏi "mission Y có phải sửa file này không" cho từng file core/student/. Kết quả:

| File | Sửa khi onboard Y? | Leak cụ thể (file:dòng) | Cách lift ra |
|---|---|---|---|
| server.py | Không* | — (tag "giao-vien"/"cham" là concept CORE, không leak) | — |
| trace.py | Không | — schema sổ chung mọi mission | — |
| student.py | Không | — | — |
| bridge.py | Không | phiếu HS `_FEEDBACK_SCHEMA` tiếng Việt (bridge.py:66) — nhưng đây agent-facing, theo `language` | (xem §1.3) |
| providers.py | Không | — | — |
| **grader.py** | **CÓ** | `_MONEY_RE` tỷ/triệu/đ (`:37`) · `_CO_KEYWORDS` KYC/consent/SĐT (`:50-52`) | **domain-pack mission cấp** |
| **verify.py** | **CÓ** | `_NUM`/`_UNIT` đơn vị tiền VN (`:18,23`) · `_NAME_STOP`/`_HONORIFIC` danh xưng VN (`:26,37`) | **language-pack mission cấp** |

\* server.py có leak GIÁN TIẾP qua grader/verify nó gọi; bản thân routing sạch.

> **CHỐT HƯỚNG (team-lead 4 định hướng craft, 12/7):** `config.yaml` của mission là **CỬA
> DUY NHẤT** core đọc mission. Mọi hằng-số-ngôn-ngữ-bài-toán đang lẩn trong core → khai báo
> ở `missions/<m>/config.yaml` (section `patterns`/`flags`), **core chỉ ĐỌC config, không
> hardcode**. Đây là chỗ "bài toán mới sửa gì" hay bị GIẤU — lộ ra ở 1 cửa thì checklist
> §6 viết quanh đúng cửa đó. Điều này ĐÈ đề xuất `core/lang/` ban đầu của tôi (xem §1.3
> đánh đổi + hybrid tôi vẫn kiến nghị cho phần language thuần).

### 1.1 LEAK A1 — verify.py (language patterns → config)
`verify.py` giả định **tiếng Việt + VND**:
- `_UNIT` = {tỷ:1e9, triệu:1e6…}, `_NUM` regex bắt "tỷ/triệu/nghìn". Mission `language: en`
  (đơn vị "million/bn", tiền USD/$) → số không parse đúng → verify vô dụng.
- `_NAME_STOP`/`_HONORIFIC`/`_NAME_RE` = {anh,chị,cô…} + regex tên riêng Việt. Domain khác
  (tên phương Tây, không danh xưng) → truy-nguồn-tên sai.

**Đề xuất (theo hướng config-cửa-duy-nhất):** khai section `patterns` trong `config.yaml`:
```yaml
patterns:                     # core đọc → dựng regex/set, KHÔNG hardcode
  units:        {tỷ: 1e9, tỉ: 1e9, triệu: 1e6, tr: 1e6, nghìn: 1e3}
  honorifics:   [anh, chị, cô, chú, ông, bà, em, khách]
  name_stopwords: [anh, chị, ..., theo]
  money_regex:  '\d[\d.]{5,}đ|\d+ ?(?:tỷ|triệu|tr\b)|CÒN \d+ NGÀY'
  name_regex:   '[A-ZĐ][a-zà-ỹ]+(?: [A-ZĐ][a-zà-ỹ]+)+'
```
`verify.py`/`grader.py` nhận `patterns` (đã parse) qua tham số → thành generic. Mission mới
chỉ sửa config.

### 1.2 LEAK A2 — grader.py (domain flags → config/keys)
`grader.py` nhồi **nghiệp vụ bank**:
- `_CO_KEYWORDS` (KYC/consent/thiếu-SĐT) = "cờ chạm" đặc thù CRM ngân hàng. Mission logistics
  không có KYC.
- `_MONEY_RE`/`_NAME_RE` = tiền + tên VN — thuộc `patterns` §1.1 (dùng chung verify+grader).

**Đề xuất:** 2 phần —
- **language** (money/name regex, fold) → `patterns` §1.1 (1 nguồn, cả verify+grader đọc).
- **domain flags** (`_CO_KEYWORDS` cờ chạm) → section `flags` trong `config.yaml`:
  ```yaml
  flags:                      # cờ chạm domain: nhãn → từ khoá nhận diện trong đáp (fold)
    "KYC":       [kyc]
    "thiếu SĐT": [thieu sdt, khong co sdt, chua co sdt]
    "consent":   [consent, chua dong y]
  ```
  (answer-keys.json vẫn giữ `co_cham` per-câu = cờ NÀO áp câu nào; `flags` = từ-khoá-nhận-diện
  mỗi cờ. Tách đúng: keys=áp-câu-nào (đã có), config=nhận-diện-thế-nào (mới)).

### 1.3 ĐÁNH ĐỔI: config-cửa-duy-nhất vs `core/lang/` (surface, không tự quyết)
Ban đầu tôi đề xuất `core/lang/{vi,en}.py` cho phần LANGUAGE thuần (units/honorific). Team-lead
chốt hướng **config = cửa duy nhất** → theo hướng đó làm CHÍNH (đã sửa §1.1-1.2). Nhưng nêu
đánh đổi để anh cân:

| | config.yaml patterns (hướng team-lead) | core/lang/{vi,en}.py (đề xuất cũ) |
|---|---|---|
| "bài mới sửa gì" | **1 cửa duy nhất — thấy hết** ✅ | 2 chỗ (config `language:` + có thể +file lang) |
| Trùng lặp | mission VN nào cũng chép lại units/honorific vào config ⚠ | 1 bản `vi.py` mọi mission VN dùng chung ✅ |
| Regex trong YAML | phải test escape cẩn thận (money_regex có `\d`) ⚠ | code Python thẳng, an toàn ✅ |

**Kiến nghị HYBRID (dung hoà):** section `patterns` trong config CHỈ khai `language: vi` +
`flags` (domain). Core có `core/lang/vi.py` làm **DEFAULT theo mã ngôn ngữ** (units/honorific/
regex — thứ THUẦN ngôn ngữ, mọi mission VN giống hệt, tránh chép lại + tránh regex-trong-YAML).
Mission CHỈ override trong config khi cần lệch default. → vẫn "1 cửa" (config khai `language`
+ lệch), nhưng không bắt mỗi mission chép lại toàn bộ tiếng Việt. **Chờ anh chốt: thuần-config
hay hybrid.** (Chi tiết cây §2.1 để hybrid; nếu thuần-config thì bỏ `core/lang/`, đọc hết từ config.)

### 1.4 LEAK B (nhẹ) — bridge.py `_FEEDBACK_SCHEMA`
Phiếu học sinh (`nop_phieu_phan_hoi` schema) văn bản tiếng Việt. Đây **agent-facing** (theo
`language`), NHƯNG hardcode trong core. Mission `en` cần phiếu tiếng Anh.
**Đề xuất (ưu tiên thấp):** default `vi` trong core, mission override qua config `feedback_schema:`
nếu cần. Không cấp bách (chưa có mission en). → xử lô cuối hoặc "later".

### 1.5 config.yaml = CONTRACT (điểm #4 team-lead — chuẩn hoá schema thành hợp đồng)
`config.yaml` là cửa DUY NHẤT core↔mission → chuẩn hoá thành contract có section rõ, core đọc
đúng schema này (validate lúc load, thiếu section bắt buộc → lỗi ngôn-ngữ-agent). Schema đích:
```yaml
mission: <tên>                # bắt buộc
language: vi                  # bắt buộc — điều khiển ngôn-ngữ-agent + default pattern pack
deadline: <ISO>               # optional

student:                      # RUNTIME học sinh (core/runtime đọc)
  tool_server: <url>          #   bắt buộc
  skill: <path>               #   relative mission
  model: <alias>              #   default target
  user_context: <str>         #   identity harness cấp
  max_turns / max_budget_usd  #   giới hạn
  feedback: <bool>            #   bật phiếu HS

tools:                        # (optional — hiện suy từ student.tool_server; nâng thành section rõ)
  server: <url>

grading:                      # (mới — gom cái đang rải) core/grading đọc
  patterns: {units, honorifics, name_stopwords, money_regex, name_regex}   # §1.1 (hoặc kế thừa lang default)
  flags:    {nhãn cờ: [từ khoá]}                                           # §1.2 domain

sandbox: {...}                # ràng buộc đề (đã có)
overrides: {...}              # override hằng số _base_ (đã có, kèm ngày+lý do)
```
Lợi: `config.py` core có 1 hàm `load_mission_cfg` validate schema này → mọi thứ core cần biết
về mission NẰM Ở ĐÂY, đọc plan config là biết onboard cần khai gì. Checklist §6 = "điền đủ
schema config này".

### 1.6 Kết luận #4
Sau khi lift A1+A2 về config (± lang-default hybrid): `core/` **0 domain/language hardcode**,
`config.yaml` là hợp đồng duy nhất → mission mới (kể cả `en`) chỉ khai config + cấp tool/seed/
keys/skill trong `missions/Y/` → **0 sửa core**. Điều kiện nghiệm thu: test `_smoke-en` (§6).

---

## 2. MỤC TIÊU #1 — MODULE-HOÁ (cây thư mục đích)

> File to là cơ học; tách theo CONCERN, giữ nguyên route + response shape (FE bám).

### 2.1 Cây đích `core/`
```
core/
├── CONTRACT.md · README.md · REFACTOR-PLAN.md
├── lang/                        # DEFAULT pattern pack theo mã ngôn ngữ (CHỈ nếu chọn HYBRID §1.3;
│   ├── __init__.py              #   thuần-config thì BỎ thư mục này, đọc hết từ config.patterns)
│   ├── vi.py                    #   default units/honorifics/name_stopwords/money+name regex (VN)
│   └── en.py                    #   default tiếng Anh (bootstrap; mission en dùng/override)
│                                #   → load_patterns(cfg): merge config.grading.patterns lên lang default
├── runtime/                     # VÒNG SDK học sinh (mission-agnostic)
│   ├── session.py               #   StudentSession (từ student.py)
│   ├── bridge.py                #   @tool MCP động từ /tools + phiếu HS
│   └── providers.py             #   provider registry (giữ nguyên)
├── store/                       # SỔ SQLite — tách trace.py 662 dòng theo bảng
│   ├── db.py                    #   class Trace: connection + _migrate + event/session core
│   ├── comments.py              #   comments & verdict (mixin/module)
│   ├── grades.py                #   grades (add/list/get/stats)
│   ├── feedback.py              #   feedback (add/review/list/coverage/aggregate helpers)
│   ├── templates.py             #   templates + batches
│   └── query.py                 #   answer/tool_calls/transcript/export/tool_history/frictions
├── grading/                     # CHẤM (mission-agnostic sau khi lift domain)
│   ├── verify.py                #   số-đối-chiếu tier-1 (nhận patterns từ config±lang-default)
│   ├── grader.py                #   L1 code + L2 LLM (nhận patterns + domain flags từ config)
│   └── teacher.py               #   phiên giáo viên bridge + CHAM_MODE/TEACHER_MODE
├── api/                         # FastAPI — tách server.py 954 dòng theo router
│   ├── app.py                   #   FastAPI() + include_router + _spawn + state (_traces/_sessions)
│   ├── deps.py                  #   _trace_for/_find_trace/_load_all_traces/load_mission_cfg
│   └── routers/
│       ├── sessions.py          #   /sessions* (create/say/interrupt/replay/list/archive/delete)
│       ├── comments.py          #   /sessions/{id}/comments + verdict
│       ├── grading.py           #   /cham /autograde /grades* /grade-stats /rubric*
│       ├── feedback.py          #   /feedback*
│       ├── teacher.py           #   /teacher-session /grader-chat
│       ├── templates.py         #   /templates* /batches*
│       ├── missions.py          #   /missions /models /tools* /skill /toolcall /export /health
│       └── tracing.py           #   /sessions/{id}/answer|tools|transcript|verify · /stats /frictions
└── config.py                    # load_mission_cfg + _base_ merge (từ student.py:load_mission_cfg)
```

### 2.2 Mapping file cũ → mới
| Cũ | Mới | Ghi chú |
|---|---|---|
| student.py `StudentSession` | runtime/session.py | |
| student.py `load_mission_cfg` | config.py | dùng chung nhiều nơi |
| bridge.py | runtime/bridge.py | + lift `_FEEDBACK_SCHEMA` (§1.3, sau) |
| providers.py | runtime/providers.py | nguyên |
| trace.py | store/*.py (6 module) | 1 class Trace ghép qua mixin/compose — API `Trace` giữ nguyên |
| verify.py | grading/verify.py | + nhận patterns (config±lang-default) |
| grader.py | grading/grader.py | + patterns + domain flags (config) |
| teacher.py | grading/teacher.py | |
| server.py | api/app.py + api/routers/*.py + api/deps.py | route path + response shape KHÔNG đổi |

**Rủi ro trace.py split:** `_migrate()` là ADDITIVE (chỉ ALTER ADD COLUMN nếu thiếu) →
schema KHÔNG đổi → **KHÔNG cần DB migration**. Ghép Trace bằng 1 class (mixin) giữ nguyên
mọi call `trace.add_grade(...)` → 0 sửa call-site. **Rủi ro đã retire.**

---

## 3. MỤC TIÊU #2 — PHÂN BIỆT API-ENDPOINT vs TOOL-MCP

Hôm nay 2 loại lẫn: `async def create_session` (endpoint) và `async def h_cham` (MCP tool)
cùng file, cùng kiểu tên. Quy ước đề xuất (nhìn tên biết loại):

| | API endpoint (FastAPI — cho FE/người) | Tool MCP (cho agent) |
|---|---|---|
| **Chỗ đặt** | `api/routers/*.py` | `runtime/bridge.py`, `grading/teacher.py` (factory) |
| **Decorator/đăng ký** | `@router.post(...)` | `tool(name=..., input_schema=...)` |
| **Naming hàm** | verb-noun tiếng Anh: `create_session`, `list_grades` | prefix `tool_` HOẶC gom trong factory rõ ràng; handler nội bộ `_handle_<toolname>` |
| **Docstring** | mô tả cho DEV (route, param, response shape) | KHÔNG cần — nghĩa cho agent nằm ở `description=`/`input_schema` (agent đọc runtime) |
| **Ngôn ngữ** | code Anh; **path + response keys giữ** (FE bám / ngôn-ngữ-agent) | code Anh; **name + input_schema + description theo `language`** (agent đọc) |

**Chốt cứng:** tool MCP name (`nop_phieu_cham`, `crm_get_customer`) là **agent-facing
identifier** — KHÔNG đổi sang tiếng Anh (agent + skill + rubric + answer-key bám). Chỉ đổi
tên hàm Python bọc chúng.

---

## 4. MỤC TIÊU #3 — ENGLISH CODE (ranh cứng per-layer)

Chỉ đổi **Python identifier** (tên hàm/biến/tham số/comment). **BĂNG ĐÔNG — KHÔNG đổi:**

| Không đổi | Vì | Ví dụ |
|---|---|---|
| Route path string | FE bám | `"/missions/{mission}/grades"`, `"/sessions/{sid}/cham"` |
| Response dict KEYS | FE bám | `"bài_chấm"`, `"kết_quả"`, `"phiên_chấm"`, `"lỗi"/"vì sao"/"làm gì tiếp"` |
| Agent-facing result keys | ngôn-ngữ-agent (sếp 10/7) | `"mã KH"`, `"CÒN N NGÀY"`, tool output |
| MCP tool name | agent/skill/key bám | `nop_phieu_cham`, `crm_*` |
| Tag value | dữ liệu sổ | `"giao-vien"`, `"cham"` |
| Verdict/label value | dữ liệu + rubric | `"✓/⚠/✗"`, `"đúng-số"`, `"thiếu-cờ"` |

**ĐƯỢC đổi:** `grades_list`→`list_graded`, `_l1_cho_bai`→`_layer1_for`, `cho_phan`→`pending_judge`,
`ket_qua`→`results` (biến local), comment tiếng Việt → English. Tức: `def` name đổi, string
literal FE/agent-facing giữ.

**Đây là chỗ #3 đụng #4/contract** → checklist §6 phải làm bất-khả-sai.

⚠ **Đề xuất mở:** đổi comment Việt→Anh làm MẤT tri thức craft dày (vd grader.py comment ghi
án lệ calibration). **Kiến nghị:** giữ comment craft-history tiếng Việt (nó là ghi chú vận
hành, không phải code-facing thuần); chỉ đổi comment giải-thích-code thuần. Cần team-lead
chốt — nếu sếp muốn Anh hết thì tuân, nhưng nêu rõ đánh đổi.

---

## 5. THỨ TỰ LÔ (mỗi lô chạy được, verify sống, không đứt hệ sếp đang dùng)

Sắp theo **rủi ro breakage tăng dần**; contract-change để CUỐI + tách riêng.

| Lô | Nội dung | Rủi ro | Verify sống | FE ảnh hưởng |
|---|---|---|---|---|
| **L0** | Tạo cây thư mục rỗng + `__init__` + di chuyển providers.py/session.py (import move thuần, ít phụ thuộc) | Thấp — import path | mọi endpoint 200 sau lô | 0 (chỉ nếu FE import BE module — kiểm) |
| **L1** | Tách `store/` từ trace.py (6 module, 1 class Trace ghép). Schema KHÔNG đổi | Thấp — DB không migrate (retired) | grades/feedback/stats endpoint 200 + số liệu khớp trước/sau | 0 |
| **L2** | Tách `api/routers/` từ server.py (route path + shape GIỮ) | Trung — nhiều route; sai path = FE gãy | curl TỪNG endpoint 200 + so response shape byte-đối-byte | 0 (nếu path giữ đúng) |
| **L3** | **LEAK A** — verify.py đọc `patterns` (config ± lang-default) thay hardcode `_UNIT`/`_NAME_STOP`/regex | Trung — logic verify nhạy (đã calibrate) | verify_session trên phiên cũ cho ĐÚNG bộ đỏ như trước (regression byte) | 0 |
| **L4** | **LEAK A** — grader.py: money/name→`patterns`, `_CO_KEYWORDS`→config `flags` | Cao — grader đã calibrate 94% | autograde ≥3 bài verdict KHỚP trước-sau refactor (regression) | 0 |
| **L5** | English-rename identifier (nhiều file, thấp kiến trúc) — route/key KHÔNG động | Trung — dễ lỡ tay đổi string FE-facing | grep khẳng định 0 route/response-key đổi + full endpoint 200 | 0 |
| **L6** | Naming convention #2 (tool_ prefix / handler rename) + docstring chuẩn | Thấp | endpoint + 1 phiên chấm SDK chạy | 0 |
| **(sau)** | LEAK B phiếu HS `en` · factory-MCP (aspirational core/README) | — | — | — |

Mỗi lô: sửa → `python3 -c ast.parse` → restart runtime (báo team-lead) → curl verify →
báo trước khi sang lô. **KHÔNG ôm nhiều lô/lần.** Nghìn dòng đổi rải 6 lô.

---

## 6. CHECKLIST "BÀI TOÁN MỚI VÀO — THÊM GÌ, SỬA GÌ" (doc chuẩn — trả lời sếp)

> Sau refactor, onboard mission Y = **THÊM trong `missions/Y/`, SỬA 0 file core/**.
> Checklist viết QUANH CONFIG CONTRACT (§1.5) — config là cửa duy nhất, điền đủ schema = xong.

**THÊM (copy `missions/_template/` → `missions/Y/`):**
1. **`config.yaml` (CỬA DUY NHẤT — điền đủ contract §1.5):**
   - `mission`, `language: <vi|en>` (bắt buộc)
   - `student:` {tool_server, skill, model, user_context, feedback, max_turns/budget}
   - `grading.patterns:` — CHỈ nếu lệch default ngôn ngữ (hybrid: bỏ trống = kế thừa `core/lang/<language>`;
     thuần-config: khai đủ units/honorifics/name_stopwords/money_regex/name_regex)
   - `grading.flags:` — cờ chạm DOMAIN {nhãn: [từ khoá nhận diện]} (thay `_CO_KEYWORDS` cũ)
   - `sandbox`/`overrides` optional (kèm ngày+lý do)
2. `tools/server.py` + `tools/functions/*.py` — tool nghiệp vụ 2 lớp (functions thuần không SDK
   + vỏ mỏng), envelope ngôn-ngữ-agent theo `language`. Tool tự hiện qua `/tools` — core KHÔNG đăng ký tay.
3. `seed/` — seeder + validator + DB.
4. `keys/answer-keys.json` — key per-câu + `co_cham` (cờ NÀO áp câu nào; từ-khoá-nhận-diện ở config.flags).
5. `skills/` — SKILL.md + rubric-cham.md.
6. `ledger/trace.db` — tự tạo (Trace tự migrate).
7. Đăng ký `registry.md` — trạng thái scaffolding.

**SỬA core (chỉ 1 trường hợp, nếu chọn HYBRID §1.3):**
- `language: <mã MỚI chưa có>` (không phải vi/en) → thêm `core/lang/<mã>.py` default 1 lần.
  Ngôn ngữ đã có → **0 sửa**. (Thuần-config: khai patterns trong config → **0 sửa core tuyệt đối**.)

**KHÔNG bao giờ đụng:** `core/api/`, `core/store/`, `core/runtime/`, `core/grading/*.py`
(logic đọc config), `core/config.py`, `configs/_base_.yaml` (trừ override qua mission config).

**Test nghiệm thu #4 — ĐÃ ĐẠT (L6, 12/7):** mission `missions/_smoke-en/` (language:en,
domain logistics, tool giả :8951, 2 câu) chạy thi+chấm end-to-end trên runtime core L0-L6
**KHÔNG SỬA 1 FILE CORE**. Biên lai: runtime tự glob mission mới · verify dùng en pack (bắt
`$1,200,000`/tên Anh, 0 đỏ oan) · grader dùng config.grading.flags (delayed/no-address thay
KYC/consent) · 2 câu ✓ · bank (vi) regression 0 lệch. Chi tiết: `missions/_smoke-en/README.md`.

---

## 7. ĐỀ XUẤT ĐỔI CONTRACT (tách riêng — team-lead cân với FE, KHÔNG tự quyết)

Team-lead dặn giữ shape; các mục dưới **chỉ là đề xuất**, mặc định KHÔNG làm nếu FE không đồng ý:

1. **(không bắt buộc)** Response keys tiếng Việt (`"bài_chấm"`, `"kết_quả"`) — GIỮ theo lệnh.
   Nếu tương lai muốn API keys ASCII cho client ngoài: cần bản v2 endpoint song song, KHÔNG
   đổi v1. → để ngỏ, không đưa vào lô nào.
2. **Không đề xuất đổi gì phá FE trong đợt này.** Refactor BE nội bộ = 0 thay đổi contract.

→ Kết luận: **đợt này KHÔNG đổi contract.** Mọi lô L0-L6 giữ route + shape nguyên. FE-1 chỉ
cần biết: BE tách module nội bộ, endpoint y nguyên → FE **không phải đổi gì theo BE** (trừ khi
FE-1 tự refactor phía FE — việc riêng của họ).

---

## 7b. ADDITIVE cho FE (điều phối team-lead 12/7 — ĐÃ LÀM sau L2)
- `GET /missions/{mission}/grading-labels` → `{mission, labels}`: nhãn chấm (chip) theo mission
  cho FE thay `QUICK_CHIPS` hardcode. Nguồn: `GRADING_LABELS` (1 nguồn, gom 2 enum trùng ở
  grader/teacher) + override `config.grading.labels` (hybrid). CHỈ THÊM, 0 đổi shape cũ. Commit `9b18542`.

## 8. PHẦN CẦN FE-1 / ĐIỀU PHỐI (team-lead)
- **Không có phần BE ép FE đổi.** Route + response shape đóng băng.
- Cần team-lead chốt: (a) comment craft-history giữ tiếng Việt hay đổi Anh hết (§4 — kiến nghị GIỮ);
  (b) **patterns THUẦN-CONFIG (mọi thứ trong config.yaml, 0-sửa-core tuyệt đối) vs HYBRID
  (`core/lang/<language>` default + config chỉ override) §1.3** — kiến nghị HYBRID (tránh mỗi
  mission VN chép lại toàn bộ + tránh regex-trong-YAML); anh chốt vì đây đúng "cửa duy nhất" của anh;
  (c) có làm test mission `_smoke-en` để #4 ĐO ĐƯỢC không (kiến nghị CÓ — không thì #4 chỉ là lời hứa).
- FE-1 song song nộp REFACTOR-PLAN-FE.md — nếu FE có import trực tiếp module BE (khó, vì
  qua HTTP) thì báo để L0 không gãy.

---

## 9. ƯỚC LƯỢNG
- ~1.400 dòng BE dịch chuyển/đổi (server 954 + trace 662 phần lớn là MOVE, không rewrite).
- Rewrite thật (logic đổi): chỉ verify.py + grader.py lift pack (~150 dòng nhạy) — cần
  regression khắt kh: verdict/đỏ KHỚP trước-sau trên phiên sổ thật.
- 6 lô, mỗi lô ~0.5-1 buổi + verify. Không ôm 1 phát.
