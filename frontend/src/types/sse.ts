// Tách từ `types.ts` (S27 T27-1) — refactor THUẦN: nội dung + comment giữ NGUYÊN VĂN,
// chỉ đổi chỗ ở. Đường import cũ `from '../types'` không đổi (barrel ở types/index.ts).

import type { ConversationStatus, OrchTask } from './conversation';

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
