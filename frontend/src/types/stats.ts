// Tách từ `types.ts` (S27 T27-1) — refactor THUẦN: nội dung + comment giữ NGUYÊN VĂN,
// chỉ đổi chỗ ở. Đường import cũ `from '../types'` không đổi (barrel ở types/index.ts).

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
