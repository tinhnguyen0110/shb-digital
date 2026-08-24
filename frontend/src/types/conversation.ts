// Tách từ `types.ts` (S27 T27-1) — refactor THUẦN: nội dung + comment giữ NGUYÊN VĂN,
// chỉ đổi chỗ ở. Đường import cũ `from '../types'` không đổi (barrel ở types/index.ts).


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
