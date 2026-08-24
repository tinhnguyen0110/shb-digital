// Tách từ `types.ts` (S27 T27-1) — refactor THUẦN: nội dung + comment giữ NGUYÊN VĂN,
// chỉ đổi chỗ ở. Đường import cũ `from '../types'` không đổi (barrel ở types/index.ts).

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
