// types.ts — shape khớp CONTRACT chung `docs/CONTRACT.md` (D-30, architect chốt S1) =
// bản thi hành gọn của SPEC §5/§9/§10/§11. BE define, FE ăn theo (1 codepath render).
// Đổi shape → sửa CONTRACT.md TRƯỚC. KHÔNG tự chế field ngoài CONTRACT.

// ── Auth (CONTRACT §1 · D-56 persona) ──
// 'customer' = khách hàng (cửa khách, chat + agent tự duyệt khoản nhỏ); 'admin' = ngân hàng
// (duyệt khoản lớn, Control Tower); 'user' = nhân viên thường (giữ backward, không admin).
export type UserRole = 'customer' | 'user' | 'admin';

export interface AuthUser {
  username: string;
  role: UserRole;
  owner_id?: string | null; // D-56 — mã khách của account (customer); admin/user = null. Thiếu (server cũ) → null.
}

// POST /api/auth/login trả {token, user} + set cookie httponly shb_token.
export interface LoginResult {
  token: string;
  user: AuthUser;
}

export type ConversationStatus = 'running' | 'waiting_approval' | 'done' | 'failed' | 'idle';

export interface Conversation {
  id: string;
  user_id?: string;
  title: string;
  status: ConversationStatus;
  sdk_session_id?: string | null;
  created_at: string;
  provider?: string; // D-45b — provider ca chạy (null = server-default)
  model?: string; // model string trong provider đó
  // S25 T25-5 — bề mặt sinh ra ca ('full' app chính · 'embed' widget nhúng). BE backfill NOT NULL
  // nên thực tế luôn có; để optional vì nhiều fixture test cũ dựng Conversation không có field này.
  // ⚠️ FE CHỈ GỬI và HIỂN THỊ/đối chiếu — TUYỆT ĐỐI không rẽ nhánh hành vi theo field này:
  // nó do CLIENT khai, chỉ ảnh hưởng trình bày (prompt variant), cấm dùng để gác quyền (DECISIONS
  // T25-5). Muốn hạn chế theo bề mặt → phải suy từ thứ server tự biết (role/token/scope).
  surface?: 'full' | 'embed';
}

export type MessageSender = 'user' | 'assistant' | 'system';

export interface Message {
  id: string;
  conv_id: string;
  ts: string;
  sender: MessageSender;
  content: string;
  meta?: Record<string, unknown> | null;
}

export type TaskStatus = 'queued' | 'running' | 'done' | 'failed';

export interface OrchTask {
  id: string;
  conv_id: string;
  role: string; // credit | legal | products | ops (§3 role động — không hardcode enum cứng)
  title: string;
  status: TaskStatus;
  input?: Record<string, unknown>;
  result?: Record<string, unknown> | null;
  queued_at?: string | null;
  started_at?: string | null;
  ended_at?: string | null;
  cost?: Record<string, unknown> | null; // jsonb {cost_usd} (T16-1) — cost "ước tính" per task
  // S16 T16-1: metrics per task (ResultMessage.usage). NULLABLE — turn/task CŨ = null → không render
  // (backward mọi ca cũ). Field-name KHỚP TokenBreakdownBar (tokenSegments) → tái dùng không adapter.
  input_tokens?: number | null;
  output_tokens?: number | null;
  cache_read_tokens?: number | null;
  cache_create_tokens?: number | null;
  duration_ms?: number | null;
  model?: string | null; // model THẬT đã chạy task (null = turn cũ)
}

// S16 T16-1: metrics MAIN per turn (messages assistant meta.metrics, role='main'). Cùng shape token.
export interface TurnMetrics {
  input_tokens?: number | null;
  output_tokens?: number | null;
  cache_read_tokens?: number | null;
  cache_create_tokens?: number | null;
  duration_ms?: number | null;
  cost_usd?: number | null;
  model?: string | null;
}

// ── Card (canvas — CONTRACT §3 · canvas-present §3). N3 vỏ-mù: agent bơm items TỰ DO, vỏ chỉ
// khoá {type, title, items}. FE render DEFENSIVE — field thiếu → bỏ qua, type lạ → default branch.
// items = unknown[] (KHÔNG ép shape cứng); từng component tự đọc field an toàn qua helper.
export interface Card {
  id: string;
  conv_id: string;
  task_id: string | null;
  type: string; // metric | checklist | options | timeline | case_file | document | approval | (lạ)
  ts: string;
  title?: string;
  items?: unknown[];
  sources?: string[];
  // field tuỳ type (agent bơm): flags?, recommended?, total_days?, action?... — đọc qua record[key]
  [key: string]: unknown;
}

export interface CardEventData {
  card: Card;
}

// approval.decided SSE (T3-2): {phieu:{id, action, status, decided_by, reason}}. FE ghép card+phieu
// (card KHÔNG xoá §6): tìm card approval có approval_id === phieu.id → cập nhật status/decided_by/reason.
export interface Phieu {
  id: string;
  action?: string;
  status: 'pending' | 'approved' | 'rejected' | 'used';
  decided_by?: string;
  reason?: string;
}
export interface ApprovalDecidedData {
  phieu: Phieu;
}

export interface ConversationFullState {
  conversation: Conversation;
  messages: Message[];
  tasks: OrchTask[];
  cards?: Card[]; // S2: canvas reload (CONTRACT §3). optional — S1 backend có thể chưa trả.
}

// ── SSE envelope (streaming-sse.md §2) ──

export type SSEEventType =
  | 'conversation.status'
  | 'task.created'
  | 'task.status'
  | 'chat.delta'
  | 'card'
  | 'toolcall'
  | 'thinking'
  | 'approval.pending'
  | 'approval.decided'
  | 'ping'; // heartbeat backend (15s) — FE bỏ qua khi parse, chỉ dùng reset watchdog (D-54)

// ── Trace (F1 — D-43): thinking + toolcall hiện trong chat (khối collapsible). ──
// toolcall (T4-1): {id, task_id, tool, summary, cost} — id khớp GET /api/audit row.id (upsert dedup).
// thinking (T4-2 BE): {task_id|null, text} — trace tạm, KHÔNG persist DB (chỉ live).
export interface ToolcallData {
  id: string;
  task_id: string | null;
  tool: string;
  summary?: string;
  cost?: Record<string, unknown> | null;
}
export interface ThinkingData {
  task_id: string | null;
  text: string;
}

// item gộp trong TraceBlock (render 1 dòng). kind phân biệt thinking vs tool.
export type TraceItem =
  | { kind: 'thinking'; id: string; task_id: string | null; text: string }
  | { kind: 'tool'; id: string; task_id: string | null; tool: string; summary?: string };

// audit row (GET /api/audit — reload trace toolcall history). Cùng shape cột tool_calls.
export interface AuditRow {
  id: string;
  task_id: string | null;
  conv_id: string;
  ts: string;
  actor: string;
  tool: string;
  input?: Record<string, unknown> | null;
  output?: Record<string, unknown> | null;
  cost?: Record<string, unknown> | null;
}

// ── Control Tower (S4 — T4-6) ──
// approval queue row (GET /api/approvals?status=pending — admin, toàn hệ).
// display (DF-B-01 T14): BE enrich mỗi row cho render người-đọc (tên khách/tiền/loan/lane) — vắng → fallback.
export interface ApprovalDisplay {
  customer_name?: string | null;
  owner_id?: string | null;
  loan_id?: string | null;
  amount_vnd?: number | null;
  lane?: string | null;
}
export interface ApprovalRow {
  id: string;
  conv_id: string;
  task_id: string | null;
  action: string;
  payload?: Record<string, unknown> | null;
  status: 'pending' | 'approved' | 'rejected' | 'used';
  decided_by?: string | null;
  reason?: string | null;
  display?: ApprovalDisplay | null;
  [key: string]: unknown;
}

// model dropdown (GET /api/models — D-45b).
export interface Provider {
  name: string;
  kind: string;
  base_url: string | null;
  models: string[];
  default: boolean;
  has_key: boolean;
  note?: string;
}
export interface ModelsResponse {
  providers: Provider[];
  default: string;
}

// compare 2-cột (POST /api/compare {question} — deliverable #5). Shape backend mới — đọc defensive.
export interface CompareResult {
  single?: CompareSide | null;
  multi?: CompareSide | null;
  [key: string]: unknown;
}
export interface CompareSide {
  text?: string;
  duration_s?: number;
  cost?: Record<string, unknown> | null;
  tool_calls?: number;
  cards?: number;
  conv_id?: string | null;
  [key: string]: unknown;
}

export interface SSEEnvelope<T = unknown> {
  type: SSEEventType;
  conversation_id: string;
  seq: number | null;
  ts: string;
  data: T;
}

export interface ChatDeltaData {
  turn_id: string;
  chunk: string;
  done: boolean;
  full_text?: string;
}

export interface ConversationStatusData {
  status: ConversationStatus;
}

export interface TaskEventData {
  task: OrchTask;
}

// 4-field error envelope (SPEC §5 / §11) — CHỈ error dùng shape này, success = resource trần.
export interface ApiError {
  code: string;
  message: string;
  hint: string;
  retryable: boolean;
}

// ── Form intake khách mới (D-57 T9-3) ──
// Card type='form' data: fields SERVER định nghĩa (FE render đúng, KHÔNG hardcode).
export interface FormField {
  name: string;
  label: string;
  type: 'text' | 'number';
  required: boolean;
}
// POST /form-submit {card_id, values} → 200 {owner_id, customer_created}.
export interface FormSubmitResult {
  owner_id: string;
  customer_created: boolean;
}

// ── Bell thông báo khách (D-57 T9-3 · GET /api/notifications) ──
export interface NotificationItem {
  type: 'approval_decided' | 'disbursed';
  title: string;
  ts: string;
  conv_id: string;
}

// ── Stats + assessments (S13 T13-1 · GET /api/stats, /api/assessments — admin) ──
// window thống nhất S16 (T16-3): 24h | 7d | 30d — thay 'today'|'7d' cũ (segmented control có 24h).
export type StatsWindow = '24h' | '7d' | '30d';

export interface StatsResponse {
  window: string;
  approvals: { approved: number; rejected: number; pending: number; auto: number };
  assessments: { green: number; yellow: number; red: number };
  conversations: { total: number; active: number };
  delta: { approvals_total: number; assessments_total: number };
  // S16 T16-3: mỗi KPI +spark 24-bucket chuẩn hoá mọi window (BE T16-2 sẽ trả). OPTIONAL —
  // thiếu → KpiCard render như cũ (backward). Shape provisional (grouped map — DECISIONS, BE khớp).
  sparks?: Partial<Record<string, number[]>>;
}

// ── S16 T16-3: cost & vận hành AI (contract architect chốt — BE T16-2 khớp NGUYÊN VĂN) ──
// GET /api/stats/cost?window=24h|7d|30d
export interface CostBreakdown {
  input_tokens: number;
  output_tokens: number;
  cache_read_tokens: number;
  cache_create_tokens: number;
}
export interface CostByModel { model: string; cost_usd: number; turns: number; total_tokens: number }
export interface CostByRole { role: string; cost_usd: number; turns: number }
export interface CostAnomaly {
  conv_id: string;
  title: string;
  cost_usd: number;
  mean: number;
  stddev: number;
  z_score: number;
}
export interface CostResponse {
  window: string;
  total_cost_usd: number;
  cost_estimated: boolean; // provider ngoài: cost SDK không tin → label "ước tính"
  breakdown: CostBreakdown;
  by_model: CostByModel[];
  by_role: CostByRole[];
  anomalies: CostAnomaly[];
  delta: { total_cost_pct: number };
}

// GET /api/stats/cost-trend?window=&bucket=hour|day&group_by=model|role → long-format buckets.
export interface CostTrendBucket { ts: string; series: Record<string, number> }
export interface CostTrendResponse { buckets: CostTrendBucket[] }
export type AssessmentLevel = 'pass' | 'green' | 'yellow' | 'red' | string; // criteria level (defensive: chấp string lạ)
export interface AssessmentCriterion {
  key: string;
  level: AssessmentLevel;
  detail?: string;
}
export interface Assessment {
  id: string | number;
  owner_id: string;
  loan_type?: string;
  loan_amount_vnd?: number;
  lane: 'green' | 'yellow' | 'red' | string; // defensive: lane lạ → default branch
  criteria: AssessmentCriterion[];
  basis?: string;
  created_at?: string;
}

// ── Agent Surface — "cái lồng nhìn thấy được" (S23 T23-1a, hợp đồng chốt ở
// sprints/plan_sprint_23.md §"HỢP ĐỒNG API" — CONTRACT.md chưa cập nhật lúc field này viết,
// BE/architect cập nhật sau; KHÔNG tự suy shape khác). GET /api/agent-surface — tờ khai quyền
// DẪN XUẤT TỪ CODE thật (0 dòng viết tay phía BE). Field KHÔNG optional trừ chỗ có lý do rõ
// (declared_read_only, `scan`) — vắng field khác coi là lỗi hợp đồng, không phải "chưa có dữ liệu".
// SHAPE NÀY ĐÃ ĐỐI CHIẾU TRỰC TIẾP với response thật (curl admin session :8888, 24/8) sau lần ráp
// lệch `tables_source` — KHÔNG chép lại nguyên văn lời kể, xác nhận field-by-field trên JSON thật.
// ⚠️ tables_source giờ CHỈ để hiển thị, value space MỞ — CẤM dùng để rẽ nhánh (dùng tables_known/
// tables_possibly_incomplete, 2 field MÁY ĐỌC bên dưới). Đây chính là bài học của lần ráp lệch trước.
export interface AgentSurfaceTablesProvenance {
  direct: string[]; // bảng chạm trực tiếp trong thân hàm
  via_calls: string[]; // bảng chạm gián tiếp qua lời gọi hàm khác (call-follow)
}
export interface AgentSurfaceTool {
  name: string;
  desc: string;
  params: string[];
  write: boolean; // Khối 2 — SUY TỪ SQL (quét literal INSERT|UPDATE|DELETE trong thân hàm)
  declared_read_only: boolean | null; // Khối 2 — từ ANNOTATIONS; null = LAB KHÔNG khai (KHÔNG phải false/read-only)
  // access_guard: ĐÓNG 2 giá trị, suy tự động từ GATED_WHITELIST — KHÔNG có giá trị thứ ba.
  access_guard: 'gated' | 'read_scope';
  // luật phụ NGOÀI access_guard chuẩn (vd D-68 notes_search: refuse mọi ca khách, không phải
  // owner-scope thường) — null cho đa số tool. PHẢI hiện NỔI BẬT khi có, không giấu tooltip
  // (cùng mức ưu tiên với mismatch — đây là finding an toàn/luật phụ THẬT).
  access_guard_detail: string | null;
  mismatch: boolean; // true ⟺ declared_read_only=true NHƯNG write=true — finding AN TOÀN THẬT, không phải lỗi hiển thị
  gated: boolean; // ∈ GATED_WHITELIST (có phanh duyệt) — trùng ý access_guard='gated', giữ cả 2 vì BE trả cả 2 (không tự suy field này từ field kia)
  tables: string[]; // Khối 3 — trích từ FROM|JOIN|UPDATE|INSERT INTO (+ call-follow)
  tables_source: string; // CHỈ HIỂN THỊ cho người đọc (vd "sql-static+call-follow") — value space MỞ, CẤM rẽ nhánh theo chuỗi này
  tables_known: boolean; // MÁY ĐỌC — false ⟺ không trích được bảng nào (khác hẳn "biết chắc 0 bảng")
  tables_possibly_incomplete: boolean; // MÁY ĐỌC — true ⟺ trích được nhưng CÓ THỂ THIẾU (hết depth/call chưa resolve)
  tables_provenance: AgentSurfaceTablesProvenance;
}
export interface AgentSurfaceRole {
  role: string;
  tools: AgentSurfaceTool[];
}
export interface AgentSurfaceVoTool {
  name: string;
  server: string;
}
// Khối 4 — mỗi guarantee có mechanism + BẰNG CHỨNG; BE chỉ trả dòng đủ điều kiện — FE không tự
// chế thêm dòng, không tự bỏ field khi render. proof_kind phân biệt CÁCH chứng minh (xem
// AgentSurface.proof_kind_legend — câu giải thích do BE trả, FE không tự diễn giải):
//   'door'         — thử THẬT qua handler thật, quan sát refusal thật (mạnh nhất, tất định).
//   'surface_scan' — không có "cửa" để thử (mệnh đề phủ định trên toàn REGISTRY) → quét AST toàn
//                    bộ bề mặt, tự báo mẫu số đã soi qua field `scan` (bắt buộc có khi proof_kind
//                    này — matching nguyên tắc "luôn hiện mẫu số", giống mẫu số T23-1b).
export interface AgentSurfaceGuaranteeScan {
  offenders: string[];
  scanned_functions: number;
  scanned_roles: number;
  unreadable: number;
  unreadable_functions: string[];
  possibly_incomplete: string[];
  suspicious_params: string[];
  scope_note: string;
}
export interface AgentSurfaceGuarantee {
  claim_vi: string;
  mechanism: string;
  proof_kind: 'door' | 'surface_scan';
  proof_tests: string[];
  scan?: AgentSurfaceGuaranteeScan; // có khi proof_kind='surface_scan'; door thường không có
}
export interface AgentSurfaceCounters {
  tools_total: number;
  tools_gated: number;
  tables_unresolved: number;
  tables_partial: number; // tables_possibly_incomplete=true — biết một phần, có thể thiếu
  mismatches: number;
  roles_failed: number;
}
export interface AgentSurface {
  generated_at: string;
  roles: AgentSurfaceRole[];
  roles_failed_names: string[]; // role KHÔNG introspect được (khác role tồn tại nhưng 0 tool) — mảng rỗng = mọi role đọc được hết
  common_retrieval_tools: AgentSurfaceTool[]; // tool tra cứu DÙNG CHUNG, KHÔNG thuộc riêng role nào — SONG SONG với roles, không nhét vào roles nào
  vo_tools: AgentSurfaceVoTool[];
  vo_tools_note: string; // giải thích vì sao 6 tool vỏ chỉ có {name,server} gọn — PHẢI hiện, không phải placeholder trang trí
  guarantees: AgentSurfaceGuarantee[];
  proof_kind_legend: Record<string, string>; // {door: "...", surface_scan: "..."} — câu giải thích 2 cách chứng minh, BE trả nguyên văn
  counters: AgentSurfaceCounters;
}

// ── Shadow agreement — sổ đối chiếu bóng "máy đề xuất X, người quyết Y" (S26 T26-2, BE T24-3).
// SHAPE ĐỐI CHIẾU response THẬT (curl admin 25/8) + đọc `backend/app/orch/shadow_reviews.py`
// (`by_lane` lúc curl đang RỖNG nên không suy shape từ dữ liệu được — phải đọc nguồn, không đoán).
//
// ⚠️ HAI CÁI BẪY, cả hai đều là "hỏng mà trông giống dữ liệu thật":
//  1. `agreement_rate = null` ⟺ CHƯA CÓ DÒNG NÀO SO ĐƯỢC. KHÔNG PHẢI 0%. Render 0% ở đây là bịa ra
//     một kết luận ("máy và người không bao giờ đồng ý") từ chỗ KHÔNG CÓ DỮ LIỆU. `0` thật (có mẫu
//     số nhưng agreed=0) là chuyện KHÁC HẲN và phải hiện là 0%.
//  2. `available = false` ⟺ ĐỌC SỔ HỎNG — và BE trả kèm TOÀN SỐ 0. Vẽ mấy số 0 đó lên màn là
//     trình bày LỖI HẠ TẦNG thành SỰ THẬT NGHIỆP VỤ ("sổ trống trơn"). Phải có nhánh riêng.
export interface ShadowAgreementByLane {
  machine_lane: string; // 'green'|'red' (BE: _OPINIONATED_LANES) — FE chỉ HIỂN THỊ, không rẽ nhánh theo chuỗi này
  comparable: number;
  agreed: number;
  disagreed: number;
}
export interface ShadowAgreementExcluded {
  // Máy TỰ QUYẾT, human_decision NULL — nghĩa là CHƯA TỪNG CÓ CƠ CHẾ để người lật, KHÔNG PHẢI
  // "người xem rồi đồng ý". Cấm gộp vào mẫu số, và khi hiện PHẢI kèm câu giải thích này.
  auto_no_human: number;
  machine_silent: number; // máy không có ý kiến (lane ngoài green|red)
}
export interface ShadowAgreementResponse {
  available: boolean;
  total_rows: number;
  comparable_rows: number;
  agreement_rate: number | null; // 0..1; null ⟺ comparable_rows === 0 (xem bẫy #1)
  agreed: number;
  disagreed: number;
  by_lane: ShadowAgreementByLane[];
  excluded: ShadowAgreementExcluded;
  note: string; // cảnh báo do BE viết — PHẢI hiện, không giấu sau tooltip
}

// ── Audit Story — "kể lại câu chuyện" cho thanh tra/hậu kiểm (S23 T23-9, BE T23-8).
// GET /api/audit/story/{application_id|receipt_code} — admin auth. SHAPE ĐÃ ĐỐI CHIẾU response
// THẬT (curl admin session :8888, 24/8, case RC-2026-100004/APP08) — KHÔNG chép theo mô tả dispatch
// (dispatch mô tả subject là "hồ sơ, khách, số tiền, loại, trạng thái" như thể nhiều field máy-đọc;
// response thật CHỈ có 1 câu văn `text` đã ghép sẵn + refs — FE render prose, không tự tách field).
// ts CÓ THỂ null (case thật: bước "Căn cứ thẩm định" không có mốc thời gian vì là một quan sát
// "không tìm thấy", không phải một sự kiện có timestamp) — PHẢI xử lý, không format ra "Invalid Date".
// ts cũng KHÔNG đồng nhất format (có bản ghi micro-giây phân-cách-space, có bản ISO chuẩn có 'T') —
// dùng parseTs() trong AuditStoryView.tsx, không tự new Date(ts) trần.
export interface AuditStoryRef {
  kind: string; // tên bảng nguồn (vd "tool_calls", "approvals", "disbursements") — value space MỞ, chỉ hiển thị
  id: string;
  ts: string | null;
}
export interface AuditStorySubject {
  application_id: string;
  owner_id: string;
  text: string; // câu văn mở đầu ĐÃ GHÉP SẴN phía BE (hồ sơ/khách/tiền/loại/trạng thái) — FE không tự bịa thêm
  refs: AuditStoryRef[];
}
export interface AuditStoryStep {
  ts: string | null; // có thể null — xem comment AuditStory phía trên
  title: string;
  text: string;
  refs: AuditStoryRef[];
}
export interface AuditStory {
  found: boolean;
  key: string; // mã người dùng đã gõ, echo lại nguyên văn
  application_id: string;
  subject: AuditStorySubject;
  steps: AuditStoryStep[]; // theo trình tự thời gian, FE giữ nguyên thứ tự BE trả (không tự re-sort — bước ts=null không sort được)
  gaps: string[]; // những gì KHÔNG có bằng chứng — FEATURE trung thực, PHẢI hiện nổi bật, không giấu xuống cuối
}
