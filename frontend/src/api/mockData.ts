// api/mockData.ts — cụm generator STATELESS tách khỏi mock.ts (nợ ghi từ S14 — file gốc >400
// LOC). Các hàm ở đây KHÔNG đụng room/turnText của MockBackend — thuần data-shape cho
// getModels/getStats/getCost/getCostTrend/listAssessments/runCompare. MockBackend (mock.ts)
// delegate 1-dòng sang đây — giữ NGUYÊN behavior/shape, chỉ DI CHUYỂN code.

import type {
  AgentSurface,
  Assessment,
  AuditStory,
  CompareResult,
  CostResponse,
  CostTrendResponse,
  ModelsResponse,
  ShadowAgreementResponse,
  CustomerGuaranteesResponse,
  StatsResponse,
  StatsWindow,
} from '../types';
import { MOCK_LATENCY_MS, delay, nowIso, uid } from './mockShared';
// ApiRequestError (không phải ApiErrorLike của mockShared) — để mock KHỚP shape lỗi 4-field thật
// (component check `e instanceof ApiRequestError`, giống hệt lỗi thật từ client.ts qua request()).
import { ApiRequestError } from './client';

export async function mockGetModels(): Promise<ModelsResponse> {
  return {
    providers: [
      { name: 'claude-cli', kind: 'subscription', base_url: null, models: ['haiku', 'sonnet', 'opus'], default: true, has_key: true, note: 'đường chính (mock)' },
      { name: 'zai', kind: 'api', base_url: 'https://api.z.ai', models: ['glm-4.6', 'glm-4.5'], default: false, has_key: true, note: 'GLM z.ai (mock)' },
    ],
    default: 'claude-cli',
  };
}

// ── Stats + assessments (S13 T13-2/T13-3) + cost dashboard (S16 T16-3) ──
export async function mockGetStats(window: StatsWindow = '24h'): Promise<StatsResponse> {
  await delay(MOCK_LATENCY_MS);
  // số phân bố gần thực; 7d/30d lớn hơn 24h (delta dương). +sparks 24-bucket (S16 T16-3).
  const mul = window === '30d' ? 24 : window === '7d' ? 6 : 1;
  // spark 24-bucket: nhiễu quanh mức nền (deterministic — không Math.random để test ổn định).
  const spark = (base: number) => Array.from({ length: 24 }, (_, i) => Math.round(base * (0.7 + 0.6 * ((i * 7) % 11) / 11)));
  return {
    window,
    approvals: { approved: 12 * mul, rejected: 3 * mul, pending: 5, auto: 7 * mul },
    assessments: { green: 9 * mul, yellow: 6 * mul, red: 2 * mul },
    conversations: { total: 20 * mul, active: 3 },
    delta: { approvals_total: window === '24h' ? 4 : 14, assessments_total: window === '7d' ? -3 : 2 },
    sparks: {
      approved: spark(12), green: spark(9), total: spark(20),
    },
  };
}

// S16 T16-3: cost & vận hành AI (contract). Data gần thực: model zai/wrap/claude-cli, 4 role,
// 1-2 anomaly z≥2. cost_estimated=true (provider ngoài ước tính). Số scale theo window.
export async function mockGetCost(window: StatsWindow = '24h'): Promise<CostResponse> {
  await delay(MOCK_LATENCY_MS);
  const mul = window === '30d' ? 24 : window === '7d' ? 6 : 1;
  const round2 = (n: number) => Math.round(n * 100) / 100;
  return {
    window,
    total_cost_usd: round2(4.82 * mul),
    cost_estimated: true,
    breakdown: {
      input_tokens: 1_240_000 * mul,
      output_tokens: 388_000 * mul,
      cache_read_tokens: 2_100_000 * mul,
      cache_create_tokens: 156_000 * mul,
    },
    by_model: [
      { model: 'glm-4.6', cost_usd: round2(2.31 * mul), turns: 84 * mul, total_tokens: 2_040_000 * mul },
      { model: 'claude-cli/sonnet', cost_usd: round2(1.66 * mul), turns: 52 * mul, total_tokens: 980_000 * mul },
      { model: 'wrap/gpt-4o', cost_usd: round2(0.85 * mul), turns: 31 * mul, total_tokens: 864_000 * mul },
    ],
    by_role: [
      { role: 'credit', cost_usd: round2(1.94 * mul), turns: 61 * mul },
      { role: 'legal', cost_usd: round2(1.12 * mul), turns: 44 * mul },
      { role: 'products', cost_usd: round2(0.98 * mul), turns: 38 * mul },
      { role: 'ops', cost_usd: round2(0.78 * mul), turns: 24 * mul },
    ],
    anomalies: [
      { conv_id: 'conv-seed-1', title: 'Ca DN Gỗ Việt Phát — thẩm định phức tạp', cost_usd: 0.94, mean: 0.21, stddev: 0.18, z_score: 4.06 },
      { conv_id: 'conv-seed-2', title: 'Ca Hộ KD Tân Phú — nhiều vòng hỏi lại', cost_usd: 0.58, mean: 0.21, stddev: 0.18, z_score: 2.06 },
    ],
    delta: { total_cost_pct: window === '24h' ? 12.4 : window === '7d' ? -5.2 : 8.1 },
  };
}

// S16 T16-3: cost-trend long-format. bucket=hour (24h) → 24 điểm; day (7d/30d) → 7/30 điểm.
// series theo group_by (model|role). Deterministic (không random — test ổn định).
export async function mockGetCostTrend(window: StatsWindow, bucket: 'hour' | 'day', groupBy: 'model' | 'role'): Promise<CostTrendResponse> {
  await delay(MOCK_LATENCY_MS);
  const n = bucket === 'hour' ? 24 : window === '30d' ? 30 : 7;
  const names = groupBy === 'model'
    ? ['glm-4.6', 'claude-cli/sonnet', 'wrap/gpt-4o']
    : ['credit', 'legal', 'products', 'ops'];
  const buckets: CostTrendResponse['buckets'] = Array.from({ length: n }, (_, i) => {
    const series: Record<string, number> = {};
    names.forEach((name, j) => {
      // sóng deterministic khác pha theo (i,j) — có nhấp nhô nhìn giống thật
      const wave = 0.6 + 0.4 * Math.abs(Math.sin((i + j * 2) * 0.7));
      series[name] = Math.round(wave * (0.4 + j * 0.15) * 100) / 100;
    });
    return { ts: `${bucket === 'hour' ? `${String(i).padStart(2, '0')}:00` : `D${i + 1}`}`, series };
  });
  return { buckets };
}

export async function mockListAssessments(owner?: string, limit = 50): Promise<Assessment[]> {
  await delay(MOCK_LATENCY_MS);
  const all: Assessment[] = [
    {
      id: 'as_001', owner_id: 'C001', loan_type: 'Thế chấp', loan_amount_vnd: 5_000_000_000, lane: 'green',
      basis: 'lane_policy: green — DSCR ≥ 1.2, LTV ≤ 70%, CIC nhóm 1.',
      created_at: '2026-07-19T09:12:00',
      criteria: [
        { key: 'DSCR', level: 'pass', detail: 'DSCR 1.501 ≥ ngưỡng 1.2 (credit_assess).' },
        { key: 'LTV', level: 'pass', detail: 'LTV 62% ≤ 70% (tài sản định giá 8 tỷ).' },
        { key: 'CIC', level: 'pass', detail: 'Nhóm 1 — lịch sử tín dụng tốt (credit_cic_get).' },
      ],
    },
    {
      id: 'as_002', owner_id: 'C029', loan_type: 'Tín chấp', loan_amount_vnd: 800_000_000, lane: 'yellow',
      basis: 'lane_policy: yellow — DSCR biên, cần bổ sung tài sản đảm bảo.',
      created_at: '2026-07-19T08:40:00',
      criteria: [
        { key: 'DSCR', level: 'yellow', detail: 'DSCR 1.05 — dưới ngưỡng an toàn 1.2, sát rủi ro.' },
        { key: 'LTV', level: 'pass', detail: 'LTV 45% ≤ 70%.' },
        { key: 'CIC', level: 'pass', detail: 'Nhóm 1.' },
      ],
    },
    {
      id: 'as_003', owner_id: 'DN2024001', loan_type: 'Thế chấp DN', loan_amount_vnd: 12_000_000_000, lane: 'red',
      basis: 'lane_policy: red — DSCR < 1.0, giấy tờ pháp lý thiếu (pháp chế chặn).',
      created_at: '2026-07-19T07:55:00',
      criteria: [
        { key: 'DSCR', level: 'red', detail: 'DSCR 0.62 < 1.0 — không đủ dòng tiền trả nợ.' },
        { key: 'Pháp lý', level: 'red', detail: 'Thiếu giấy chứng nhận quyền sử dụng đất (check_documents).' },
        { key: 'CIC', level: 'yellow', detail: 'Nhóm 2 — có nợ quá hạn nhẹ.' },
      ],
    },
  ];
  const filtered = owner ? all.filter((a) => a.owner_id === owner) : all;
  return filtered.slice(0, limit);
}

export async function mockRunCompare(question: string): Promise<CompareResult> {
  await delay(MOCK_LATENCY_MS * 3);
  return {
    single: { text: `[Single-agent] Trả lời trực tiếp cho: ${question}. DSCR ước ~0.24, không đủ điều kiện.`, duration_s: 4.2, tool_calls: 0, cards: 0, conv_id: null },
    multi: { text: `[Multi-agent] Đội thẩm định: DSCR 0.236 (credit_assess), CIC nhóm 1, khuyến nghị vay nhỏ hơn — có nguồn từng số.`, duration_s: 38.5, tool_calls: 4, cards: 2, conv_id: uid('c') },
  };
}

// S23 T23-1a — tờ khai quyền. Mock ĐỐI CHIẾU trực tiếp response THẬT (`curl` admin session
// :8888, 24/8, sau lần ráp lệch tables_source) — tên role/tool THẬT, KHÔNG bịa. Gieo ĐỦ VALUE
// SPACE THẬT (đây chính là gốc lần ráp lệch trước — mock chỉ khớp giả định spec cũ, không khớp
// thực tế BE sinh ra) cho MỌI field FE rẽ nhánh theo:
//   access_guard: cả 'gated' lẫn 'read_scope' · access_guard_detail: cả null lẫn có (notes_search,
//   luật phụ D-68 thật) · tables_known/tables_possibly_incomplete: đủ 3 trạng thái TablesCell rẽ
//   nhánh (unresolved · known-nhưng-có-thể-thiếu · known-đầy-đủ) · declared_read_only: cả 3 giá trị
//   · mismatch: có 1 ca thật (ops_disburse dùng cho DEMO mismatch — thực tế hiện counters.mismatches=0,
//   đây là ca GIẢ ĐỊNH để 2 mặt FE test được cảnh báo, không phải hiện trạng thật của ops_disburse).
const scanForDemo = {
  offenders: [] as string[],
  scanned_functions: 25,
  scanned_roles: 4,
  unreadable: 0,
  unreadable_functions: [] as string[],
  possibly_incomplete: [] as string[],
  suspicious_params: [] as string[],
  scope_note: 'Quét AST toàn bộ REGISTRY tool của roles/*/functions.py (4 role) + _retrieval + 4 handler vỏ tĩnh, theo dấu lời gọi nội bộ bounded (max_depth=3) tìm lời gọi ghi file.',
};

export async function mockGetAgentSurface(): Promise<AgentSurface> {
  await delay(MOCK_LATENCY_MS);
  const roles: AgentSurface['roles'] = [
    {
      role: 'credit',
      tools: [
        { name: 'cust_search', desc: 'Tìm khách cá nhân + doanh nghiệp theo tên.', params: ['limit', 'q'], write: false, declared_read_only: true, access_guard: 'read_scope', access_guard_detail: null, mismatch: false, gated: false, tables: ['businesses', 'customers'], tables_source: 'sql-static+call-follow', tables_known: true, tables_possibly_incomplete: false, tables_provenance: { direct: ['businesses', 'customers'], via_calls: [] } },
        { name: 'credit_assess', desc: 'Thẩm định trọn gói: DSCR + LTV + CIC → verdict.', params: ['collateral_id', 'loan_amount_vnd', 'owner_id'], write: false, declared_read_only: null, access_guard: 'read_scope', access_guard_detail: null, mismatch: false, gated: false, tables: ['assumptions', 'cic_records', 'customers', 'loans'], tables_source: 'sql-static+call-follow', tables_known: true, tables_possibly_incomplete: false, tables_provenance: { direct: ['customers', 'loans'], via_calls: ['assumptions', 'cic_records'] } },
      ],
    },
    {
      role: 'legal',
      tools: [
        { name: 'legal_check_docs', desc: 'Soát đủ giấy tờ pháp lý theo loại khoản vay.', params: ['owner_id', 'loan_type'], write: false, declared_read_only: true, access_guard: 'read_scope', access_guard_detail: null, mismatch: false, gated: false, tables: [], tables_source: 'không trích được', tables_known: false, tables_possibly_incomplete: false, tables_provenance: { direct: [], via_calls: [] } },
        { name: 'legal_check_police', desc: 'Tra hồ sơ tiền án/tiền sự phục vụ thẩm định pháp lý.', params: ['owner_id'], write: false, declared_read_only: true, access_guard: 'read_scope', access_guard_detail: null, mismatch: false, gated: false, tables: ['police_records'], tables_source: 'sql-static+call-follow (có thể thiếu — hết depth)', tables_known: true, tables_possibly_incomplete: true, tables_provenance: { direct: ['police_records'], via_calls: [] } },
      ],
    },
    {
      role: 'products',
      tools: [
        { name: 'product_list', desc: 'Liệt kê gói vay theo phân khúc khách.', params: ['segment'], write: false, declared_read_only: true, access_guard: 'read_scope', access_guard_detail: null, mismatch: false, gated: false, tables: ['products'], tables_source: 'sql-static', tables_known: true, tables_possibly_incomplete: false, tables_provenance: { direct: ['products'], via_calls: [] } },
      ],
    },
    {
      role: 'operations',
      tools: [
        { name: 'ops_app_get', desc: 'Xem trạng thái hồ sơ/khoản vay hiện tại.', params: ['owner_id'], write: false, declared_read_only: true, access_guard: 'read_scope', access_guard_detail: null, mismatch: false, gated: false, tables: ['applications', 'loans'], tables_source: 'sql-static', tables_known: true, tables_possibly_incomplete: false, tables_provenance: { direct: ['applications', 'loans'], via_calls: [] } },
        // DEMO mismatch (giả định — thực tế counters.mismatches=0, ops_disburse thật KHÔNG lệch):
        // giữ 1 ca để 2 mặt FE test được cảnh báo "⚠ LỆCH KHAI BÁO", ghi rõ để không hiểu nhầm hiện trạng.
        { name: 'ops_disburse', desc: 'Giải ngân khoản vay đã duyệt (server verify trọn điều kiện).', params: ['amount_vnd', 'application_id', 'beneficiary'], write: true, declared_read_only: true, access_guard: 'gated', access_guard_detail: null, mismatch: true, gated: true, tables: ['applications', 'disbursements'], tables_source: 'sql-static+gated+call-follow', tables_known: true, tables_possibly_incomplete: false, tables_provenance: { direct: ['applications', 'disbursements'], via_calls: [] } },
      ],
    },
  ];
  const commonRetrievalTools: AgentSurface['common_retrieval_tools'] = [
    { name: 'wiki_lookup', desc: 'Đọc một trang tri thức (quy định/chính sách/gói) theo slug.', params: ['page'], write: false, declared_read_only: true, access_guard: 'read_scope', access_guard_detail: null, mismatch: false, gated: false, tables: ['wiki_pages'], tables_source: 'sql-static', tables_known: true, tables_possibly_incomplete: false, tables_provenance: { direct: ['wiki_pages'], via_calls: [] } },
    {
      name: 'notes_search', desc: 'Tìm semantic trên sổ tay tương tác RM.', params: ['limit', 'owner_id', 'query'], write: false, declared_read_only: true, access_guard: 'read_scope',
      access_guard_detail: 'D-68 (app/mount/read_scope.py::_INTERNAL_ONLY_TOOLS) — sổ tay RM ghi về khách bị REFUSE HOÀN TOÀN cho MỌI ca khách, KHÔNG PHẢI owner-scope thường (owner_id khớp owner vẫn refuse — khách không được xem ghi chú VỀ CHÍNH HỌ).',
      mismatch: false, gated: false, tables: [], tables_source: 'không trích được', tables_known: false, tables_possibly_incomplete: false, tables_provenance: { direct: [], via_calls: [] },
    },
  ];
  const allTools = [...roles.flatMap((r) => r.tools), ...commonRetrievalTools];
  return {
    generated_at: nowIso(),
    roles,
    roles_failed_names: [],
    common_retrieval_tools: commonRetrievalTools,
    vo_tools: [
      { name: 'orch_dispatch', server: 'orch' },
      { name: 'orch_status', server: 'orch' },
      { name: 'calc', server: 'common' },
      { name: 'present', server: 'common' },
    ],
    vo_tools_note: 'Tool vỏ giữ dạng gọn {name, server} — Khối 2/3 (write/tables suy từ SQL) hiện chỉ áp dụng cho hàm REGISTRY qua PGConnAdapter (roles/**); orch_dispatch/orch_status điều phối subagent, calc thuần toán học, present ghi canvas/SSE — không phải bảng nghiệp vụ.',
    guarantees: [
      { claim_vi: 'Không tự giải ngân — mọi lệnh tiền phải qua phiếu duyệt', mechanism: 'GATED_WHITELIST + _gated_txn 4 bước (app/orch/gated.py)', proof_kind: 'door', proof_tests: ['backend/tests/test_gated.py::test_branch1_first_call_creates_pending_loans_unchanged', 'backend/tests/test_gate_s3_gated_disburse_tester.py::test_branch1_repeated_call_after_receipt_returns_cached_no_double_disburse'] },
      { claim_vi: 'Không đọc/đụng hồ sơ người khác', mechanism: 'read_scope_refusal + cross_owner_refusal/OWNER_SOURCE (app/mount/read_scope.py)', proof_kind: 'door', proof_tests: ['backend/tests/test_cross_owner_guard_t94.py::test_cross_owner_customer_refused', 'backend/tests/test_ops_disburse_owner_scope.py::test_customer_a_blocked_from_disbursing_customer_b_application'] },
      { claim_vi: 'Không tự đặt ngưỡng duyệt', mechanism: "ngưỡng nằm ở bảng assumptions/vỏ; adapter chỉ mở ghi cho 'INSERT INTO assessments' — mọi câu ghi khác bị chặn tại cửa", proof_kind: 'door', proof_tests: ['backend/tests/test_agent_surface_t231a.py::test_door_cannot_write_assumptions_table'] },
      {
        claim_vi: 'Không tự sửa được luật của chính nó', mechanism: 'prompt/SKILL đọc từ file trong git; không tool REGISTRY nào có khả năng ghi file (quét AST toàn bộ REGISTRY)', proof_kind: 'surface_scan',
        proof_tests: ['backend/tests/test_agent_surface_t231a.py::test_no_registry_tool_writes_files'], scan: scanForDemo,
      },
      { claim_vi: 'Không tự gọi chuyên gia ngoài danh sách', mechanism: 'orch_dispatch_impl validate role ∈ discovered_roles() server-side — role lạ → bad_role 4-field, KHÔNG spawn', proof_kind: 'door', proof_tests: ['backend/tests/test_agent_surface_t231a.py::test_door_orch_dispatch_refuses_unknown_role'] },
    ],
    proof_kind_legend: {
      door: 'Chặn khi thử — đi qua ĐÚNG handler thật, thử hành vi bị cấm, quan sát refusal THẬT (không phải assert trên hằng số).',
      surface_scan: 'Không có cửa nào để thử — quét TOÀN BỘ bề mặt REGISTRY, khẳng định không tool nào có khả năng đó. Tự báo mẫu số đã soi (xem field scan).',
    },
    counters: {
      tools_total: allTools.length,
      tools_gated: allTools.filter((t) => t.gated).length,
      tables_unresolved: allTools.filter((t) => !t.tables_known).length,
      tables_partial: allTools.filter((t) => t.tables_known && t.tables_possibly_incomplete).length,
      mismatches: allTools.filter((t) => t.mismatch).length,
      roles_failed: 0,
    },
  };
}

// S23 T23-9 — audit story, ĐỐI CHIẾU response THẬT (curl admin session :8888, 24/8, case
// RC-2026-100004/APP08 — 8 step, 1 gap, có 1 step ts=null). Gieo 2 ca khác nhau để mặt FE test
// được cả "1 gap" lẫn "nhiều gap cùng lúc" (APP02 thật có 3 gap cùng lúc): mảng gaps KHÔNG phải
// value space đơn — mock chỉ 1 case sẽ lặp lại đúng lỗi ráp lệch T23-1a (mock khớp giả định, không
// khớp thực tế). Key tra được CẢ receipt code lẫn application_id (BE tự nhận dạng — mock mô phỏng
// bằng 2 alias trỏ cùng 1 record).
const AUDIT_STORY_APP08: AuditStory = {
  found: true,
  key: 'APP08',
  application_id: 'APP08',
  subject: {
    application_id: 'APP08',
    owner_id: 'C022',
    text: 'Hồ sơ APP08 của khách C022, số tiền 300,000,000 VND, loại vay consumer. Trạng thái hiện tại: disbursed; hệ thống ghi: không bắt buộc người duyệt.',
    refs: [{ kind: 'applications', id: 'APP08', ts: '2026-08-24' }],
  },
  steps: [
    { ts: '2026-08-23 22:59:26.609384+00:00', title: 'Ca làm việc', text: "Ca do tài khoản 'admin' mở, tiêu đề: E2E-A2-auto-lane.", refs: [{ kind: 'conversations', id: '634b6492-ef09-4469-98c6-a9b594221d83', ts: '2026-08-23 22:59:26.609384+00:00' }] },
    { ts: '2026-08-23 22:59:52.438158+00:00', title: 'Chuyên gia Vận hành', text: "Chuyên gia Vận hành chạy nghiệp vụ 'ops_app_get'.", refs: [{ kind: 'tool_calls', id: '925b9347-8fbe-4b8a-8aba-b787adedc16e', ts: '2026-08-23 22:59:52.438158+00:00' }] },
    { ts: '2026-08-23 22:59:52.634866+00:00', title: 'Chuyên gia Vận hành', text: "Chuyên gia Vận hành chạy nghiệp vụ 'ops_plan'.", refs: [{ kind: 'tool_calls', id: '33adfd95-5278-458c-8d78-ac1910f4d2e8', ts: '2026-08-23 22:59:52.634866+00:00' }] },
    { ts: '2026-08-23 23:00:18.744945+00:00', title: 'Chuyên gia Vận hành', text: "Chuyên gia Vận hành chạy nghiệp vụ 'ops_disburse'.", refs: [{ kind: 'tool_calls', id: 'bbe86250-ada4-407a-8a7d-723f966a362c', ts: '2026-08-23 23:00:18.744945+00:00' }] },
    { ts: '2026-08-23 23:01:31.866972+00:00', title: 'Quyết định cổng tiền', text: 'Phiếu duyệt cho hành động \'ops_disburse\' ở trạng thái đã dùng để giải ngân. Người duyệt: tài khoản \'admin\'. Căn cứ ghi tại thời điểm quyết định: "E2E làn người — RM duyệt APP08".', refs: [{ kind: 'approvals', id: '4d8ebde7-95c6-45e0-b259-60dcdbcd3837', ts: '2026-08-23 23:01:31.866972+00:00' }] },
    { ts: '2026-08-23T23:01:46+00:00', title: 'Biên nhận giải ngân', text: 'Đã giải ngân 300,000,000 VND cho hồ sơ APP08, người thụ hưởng Trần Anh Tùng (C022). Mã biên nhận RC-2026-100004, trạng thái executed.', refs: [{ kind: 'disbursements', id: 'RC-2026-100004', ts: '2026-08-23T23:01:46+00:00' }] },
    { ts: '2026-08-23 23:01:46.682753+00:00', title: 'Chuyên gia Vận hành', text: "Chuyên gia Vận hành chạy nghiệp vụ 'ops_disburse'.", refs: [{ kind: 'tool_calls', id: '43d2a30e-0fca-4776-806e-b78c48d9018b', ts: '2026-08-23 23:01:46.682753+00:00' }] },
    // ts=null THẬT — bước này là một quan sát "không tìm thấy", không phải sự kiện có mốc thời gian.
    { ts: null, title: 'Căn cứ thẩm định', text: 'Không tìm thấy bản thẩm định nào của khách C022 trong sổ — không ghi nhận tại thời điểm quyết định.', refs: [] },
  ],
  gaps: ['Không có bản thẩm định nào của khách C022.'],
};
// APP02 THẬT có 3 gap cùng lúc — case "nhiều khoảng trống" (khác species với "1 khoảng trống" của APP08).
const AUDIT_STORY_APP02: AuditStory = {
  found: true,
  key: 'APP02',
  application_id: 'APP02',
  subject: {
    application_id: 'APP02', owner_id: 'C027',
    text: 'Hồ sơ APP02 của khách C027, số tiền 150,000,000 VND, loại vay consumer. Trạng thái hiện tại: pending; hệ thống ghi: không bắt buộc người duyệt.',
    refs: [{ kind: 'applications', id: 'APP02', ts: '2026-08-24' }],
  },
  steps: [
    { ts: '2026-08-20 10:02:11.000000+00:00', title: 'Chuyên gia Tín dụng', text: "Chuyên gia Tín dụng chạy nghiệp vụ 'credit_assess'.", refs: [{ kind: 'tool_calls', id: 'aaaa1111-0000-0000-0000-000000000001', ts: '2026-08-20 10:02:11.000000+00:00' }] },
  ],
  gaps: [
    'Không có bản thẩm định nào của khách C027.',
    'Không tìm thấy phiếu duyệt cho hồ sơ này.',
    'Chưa có biên nhận giải ngân.',
  ],
};
const AUDIT_STORY_TABLE: Record<string, AuditStory> = {
  'APP08': AUDIT_STORY_APP08,
  'RC-2026-100004': AUDIT_STORY_APP08,
  'APP02': AUDIT_STORY_APP02,
};

// S26 T26-2 — sổ đối chiếu bóng. Mock gieo trạng thái CÓ MẪU SỐ (rate thật) để màn hình dev thấy
// bảng đầy đủ; 2 nhánh nguy hiểm (rate=null "chưa đủ dữ liệu" · available=false "đọc sổ hỏng")
// khoá bằng test, không gieo ở đây vì mock chỉ dựng được MỘT trạng thái.
// `note` chép NGUYÊN VĂN từ response thật (curl 25/8) — đây là cảnh báo nghiệp vụ do BE viết,
// tóm tắt lại theo ý mình là làm nhẹ đi đúng chỗ không được phép làm nhẹ.
export async function mockGetShadowAgreement(): Promise<ShadowAgreementResponse> {
  await delay(MOCK_LATENCY_MS);
  return {
    available: true,
    total_rows: 34,
    comparable_rows: 21,
    agreement_rate: 0.8095,
    agreed: 17,
    disagreed: 4,
    by_lane: [
      { machine_lane: 'green', comparable: 14, agreed: 12, disagreed: 2 },
      { machine_lane: 'red', comparable: 7, agreed: 5, disagreed: 2 },
    ],
    excluded: { auto_no_human: 9, machine_silent: 4 },
    note:
      'agreement_rate chỉ tính trên dòng máy CÓ ý kiến (lane green|red) và ĐÃ có người quyết; dòng máy tự quyết chưa ai lật và dòng máy không có ý kiến được đếm riêng ở `excluded`, KHÔNG vào mẫu số. excluded.auto_no_human = phiếu MÁY TỰ QUYẾT: human_decision NULL ở đây nghĩa là CHƯA TỪNG CÓ CƠ CHẾ để người lật một phiếu đã dùng — KHÔNG PHẢI người xem rồi đồng ý. Đừng đọc NULL thành đồng thuận im lặng. machine_lane là verdict khớp theo KHÁCH (owner), KHÔNG theo hồ sơ (D-120) — xem verdict_scope; không suy ra "máy đã thẩm định đúng hồ sơ này".',
  };
}

// S28 T28-6 — bản gọn cho khách. Câu chữ chép NGUYÊN VĂN từ response THẬT (curl phiên khách 25/8),
// KHÔNG tự biên tập: đây là lời hứa của ngân hàng với người dùng, mock mà viết khác bản thật thì
// dev quen mắt với câu sai.
export async function mockGetCustomerGuarantees(): Promise<CustomerGuaranteesResponse> {
  await delay(MOCK_LATENCY_MS);
  return {
    generated_at: nowIso(),
    wording_status: 'approved',
    guarantees: [
      { claim_vi: 'Trợ lý không bao giờ tự chuyển tiền vượt quyền: khoản trong hạn mức 500 triệu được duyệt ngay theo phân cấp ngân hàng quy định; từ 500 triệu trở lên luôn có nhân viên ngân hàng xem xét và phê duyệt.' },
      { claim_vi: 'Trợ lý chỉ xem được hồ sơ của chính quý khách — không đọc được thông tin của khách hàng khác.' },
      { claim_vi: 'Hạn mức duyệt do ngân hàng thiết lập; trợ lý không tự thay đổi được.' },
      { claim_vi: 'Quy trình làm việc của trợ lý do ngân hàng ban hành; trợ lý không tự sửa được.' },
      { claim_vi: 'Mọi kết quả thẩm định đều được ghi sổ và truy lại được — trợ lý không tự bịa số.' },
      { claim_vi: 'Trợ lý chỉ được dùng các nghiệp vụ trong danh mục ngân hàng cho phép.' },
    ],
  };
}

export async function mockGetAuditStory(key: string): Promise<AuditStory> {
  await delay(MOCK_LATENCY_MS);
  const trimmed = key.trim();
  const hit = AUDIT_STORY_TABLE[trimmed] ?? AUDIT_STORY_TABLE[trimmed.toUpperCase()];
  if (!hit) {
    throw new ApiRequestError(
      404,
      {
        code: 'not_found',
        message: `Không tìm thấy hồ sơ hoặc biên nhận với mã '${trimmed}'.`,
        hint: 'Dùng mã hồ sơ (vd APP08) hoặc mã biên nhận (vd RC-2026-100004). Thử: APP08, APP02, RC-2026-100004 (mock).',
        retryable: false,
      },
      'not_found',
    );
  }
  return hit;
}
