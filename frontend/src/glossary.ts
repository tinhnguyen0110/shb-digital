// glossary.ts — Việt-hoá mặt hiển thị (user chốt: "trả ra user những viết tắt hay id user không
// biết không hiểu"). Đo trên 20 transcript eval: 445 lượt rò rỉ/20 ca — mã nội bộ (C9xx/L0xx/
// COL9xx/APPxx), enum/thuật ngữ thô (CIC/DSCR/LTV/eligible/lane/needs_info/...), tên tool
// (cust_get/credit_assess/...). Nguồn định nghĩa: deploy/seed/wiki/chung/glossary.md (KHÔNG viết
// định nghĩa thứ hai — text explain ở đây rút gọn từ glossary.md, ý nghĩa GIỮ NGUYÊN).
//
// Persona-aware (team-lead chốt 23/8, đảo được — D-71):
// - CỬA NGÂN HÀNG (role user/admin — RM/quản lý) GIỮ NGUYÊN thuật ngữ/enum (RM muốn thấy "DSCR
//   1.513" — dịch ra là chậm hơn, coi thường nghề). Chỉ thêm giải thích khi hover (từ *_EXPLAIN).
// - CỬA KHÁCH (role customer) → dịch hẳn: "DSCR" → "Khả năng trả nợ", lane "yellow" → "Cần cán bộ
//   xem lại", "needs_info" → "Cần bổ sung thông tin".
// FIELD_LABEL và TOOL_LABEL dịch CHO CẢ HAI CỬA — đây không phải thuật ngữ nghiệp vụ RM cần giữ,
// chỉ là tên khoá kỹ thuật (snake_case) xấu với mọi người, kể cả RM.
//
// N3 vỏ-mù giữ nguyên: role/tool ĐỘNG (CONTRACT §3, thêm bất cứ lúc nào) — MỌI hàm ở đây fallback
// `?? raw`, khoá lạ → hiện nguyên bản, KHÔNG BAO GIỜ nuốt thành rỗng/undefined.
//
// KHÔNG áp cho lời văn agent trong bong bóng chat (SPEC §15 cấm parse text agent) — CHỈ áp field
// có cấu trúc: card.items[].name/value, card action, citation source, approval item label/value.

import type { UserRole } from './types';
import { parseMcpTool } from './lib/mcpTool';

export type Persona = 'bank' | 'customer';

// role 'customer' = cửa khách; 'user' (RM) và 'admin' (quản lý) đều là cửa ngân hàng (D-56).
export function personaOf(role: UserRole): Persona {
  return role === 'customer' ? 'customer' : 'bank';
}

// ── field key (label của item/param) — dịch CHO CẢ HAI CỬA, không phải thuật ngữ nghiệp vụ ──
const FIELD_LABEL: Record<string, string> = {
  amount: 'Số tiền (VND)',
  amount_vnd: 'Số tiền (VND)',
  application_id: 'Mã hồ sơ',
  beneficiary: 'Người thụ hưởng',
  collateral_id: 'Mã tài sản đảm bảo',
  income_override_vnd: 'Thu nhập xác minh (VND)',
  loan_amount_vnd: 'Số tiền vay (VND)',
  loan_id: 'Mã khoản vay',
  loan_type: 'Loại vay',
  new_loan_vnd: 'Số tiền vay thêm (VND)',
  owner_id: 'Mã khách hàng',
  customer_id: 'Mã khách hàng',
  purpose_code: 'Mục đích vay',
  term_months: 'Kỳ hạn (tháng)',
  lane: 'Phân loại hồ sơ',
  action: 'Hành động',
  decision: 'Quyết định',
  reason: 'Lý do',
};

export function fieldLabel(raw: string): string {
  return FIELD_LABEL[raw] ?? raw;
}

// ── tool name → nhãn Việt — dịch CHO CẢ HAI CỬA (khoá kỹ thuật, không phải "tiếng nghề" cần giữ).
// Danh sách khớp `roles/*/functions.py` + `roles/_retrieval/functions.py` (grep def, 23/8). Tool
// KHÔNG có trong bảng (thêm mới sau) → fallback raw — chữ xấu còn hơn mất chữ.
const TOOL_LABEL: Record<string, string> = {
  cust_get: 'Tra hồ sơ khách hàng',
  cust_search: 'Tìm khách hàng',
  credit_assess: 'Thẩm định tín dụng',
  credit_cic_get: 'Tra CIC',
  legal_check_compliance: 'Soát tuân thủ pháp lý',
  legal_check_docs: 'Soát giấy tờ pháp lý',
  legal_check_police: 'Tra án tích/công an',
  legal_classify_profile: 'Phân loại hồ sơ pháp lý',
  legal_related_exposure: 'Tra dư nợ nhóm liên quan',
  legal_verify_employment: 'Xác minh việc làm/thu nhập',
  notes_search: 'Tìm ghi chú tương tác',
  ops_app_get: 'Tra hồ sơ vay',
  ops_disburse: 'Giải ngân',
  disburse: 'Giải ngân',
  ops_plan: 'Lập lộ trình xử lý',
  product_list: 'Danh mục gói vay',
  product_suggest: 'Gợi ý gói vay',
  wiki_lookup: 'Tra cứu quy định',
  wiki_related_docs: 'Văn bản liên quan',
  wiki_search: 'Tìm kiếm quy định',
  orch_dispatch: 'Giao việc',
  orch_status: 'Xem bảng việc',
  present: 'Trình bày kết quả',
  calc: 'Tính toán',
  // S30 T30-1: 3 tool có thật trong DB nhưng thiếu nhãn ⇒ cửa khách phải ẩn dòng (fail-closed),
  // khách thấy ít bước hơn số bước thật. Chữ dưới đây do team-lead cấp NGUYÊN VĂN — không sửa tại
  // chỗ (giọng xưng hô "quý khách" khớp toàn màn khách là chủ ý của họ, không phải dài dòng).
  present_form: 'Mở biểu mẫu hồ sơ',
  purpose_resolve: 'Xác định mục đích vay',
  ops_my_applications: 'Tra cứu hồ sơ vay của quý khách',
};

export function toolLabel(raw: string): string {
  return TOOL_LABEL[raw] ?? raw;
}

/**
 * Tool này ĐÃ CÓ nhãn Việt được duyệt chưa?
 *
 * S30 T30-1 (FAIL tester): `toolLabel` fallback `?? raw` là **fail-OPEN** — tool chưa có trong bảng
 * thì trả về đúng tên thô (`present_form`). Ở cửa ngân hàng thì đúng ("chữ xấu còn hơn mất chữ"),
 * nhưng ở CỬA KHÁCH thì fallback đó chính là cái rò rỉ: khách thấy `present_form` trong khối
 * "Diễn tiến đội". Hàm này để call-site hướng-ra-khách hỏi TRƯỚC rồi mới quyết hiện/ẩn — tức
 * fail-CLOSED, thay vì tin vào giá trị trả về của một hàm vốn thiết kế để fail-open.
 *
 * KHÔNG sửa `toolLabel` thành fail-closed: cửa ngân hàng đang dựa đúng vào hành vi cũ (N3 vỏ-mù,
 * tool động thêm bất cứ lúc nào — RM thà thấy tên thô còn hơn thấy khoảng trắng).
 */
export function hasToolLabel(raw: string): boolean {
  return Object.prototype.hasOwnProperty.call(TOOL_LABEL, raw);
}

// ── enum/status VALUE — persona-aware: bank giữ raw + hover explain; customer dịch hẳn.
// Khoá VIẾT THƯỜNG (so khớp case-insensitive ở call site — data thật lúc HOA lúc thường). ──
const STATUS_LABEL: Record<string, string> = {
  eligible: 'Đủ điều kiện',
  ineligible: 'Không đủ điều kiện',
  needs_info: 'Cần bổ sung thông tin',
  yellow: 'Cần cán bộ xem lại',
  green: 'Tự động đủ điều kiện',
  red: 'Không đạt điều kiện',
  human_review_required: 'Cần người xem xét',
  secured: 'Có tài sản đảm bảo',
  consumer: 'Vay tín chấp',
  not_required: 'Không cần duyệt',
  pending: 'Đang chờ duyệt',
  granted: 'Đã duyệt',
  denied: 'Bị từ chối',
  ready_to_disburse: 'Sẵn sàng giải ngân',
};

// giải thích ngắn cho cửa ngân hàng (hover) — rút từ glossary.md, không đổi ý nghĩa.
const STATUS_EXPLAIN: Record<string, string> = {
  eligible: 'Hồ sơ đạt tiêu chí thẩm định tự động.',
  ineligible: 'Hồ sơ KHÔNG đạt tiêu chí thẩm định tự động.',
  needs_info: 'Thiếu thông tin để thẩm định — cần bổ sung trước khi kết luận.',
  yellow: 'Lane vàng — hồ sơ bắt buộc trình người có thẩm quyền (không tự-duyệt).',
  green: 'Lane xanh — đủ điều kiện xét tự-duyệt trong hạn mức.',
  red: 'Lane đỏ — không đạt điều kiện, khuyến nghị từ chối.',
  human_review_required: 'Vượt hạn mức tự-duyệt hoặc thuộc diện rủi ro — cần người ký duyệt.',
  secured: 'Khoản vay có tài sản thế chấp/cầm cố.',
  consumer: 'Khoản vay tín chấp (không tài sản đảm bảo).',
  not_required: 'Hồ sơ tự-duyệt được, không cần phiếu người ký.',
  pending: 'Phiếu duyệt đang chờ người có thẩm quyền ký.',
  granted: 'Người có thẩm quyền đã ký duyệt.',
  denied: 'Người có thẩm quyền đã từ chối.',
  ready_to_disburse: 'Hồ sơ đã qua đủ bước, sẵn sàng gọi giải ngân.',
};

export function statusLabel(raw: string, persona: Persona): string {
  if (persona === 'bank') return raw;
  const key = raw.toLowerCase();
  return STATUS_LABEL[key] ?? raw;
}

export function statusExplain(raw: string): string | undefined {
  return STATUS_EXPLAIN[raw.toLowerCase()];
}

// ── thuật ngữ nghiệp vụ (chỉ tiêu/tên chỉ số) — persona-aware, giống status ──
const TERM_LABEL: Record<string, string> = {
  DSCR: 'Khả năng trả nợ',
  LTV: 'Tỷ lệ vay/tài sản',
  CIC: 'Lịch sử tín dụng',
  GDBĐ: 'Đăng ký giao dịch bảo đảm',
  TSĐB: 'Tài sản bảo đảm',
};

const TERM_EXPLAIN: Record<string, string> = {
  DSCR: 'Hệ số khả năng trả nợ = thu nhập tháng / tổng nghĩa vụ trả tháng.',
  LTV: 'Tỷ lệ cho vay trên giá trị tài sản thế chấp = khoản vay / giá trị định giá.',
  CIC: 'Hệ thống thông tin tín dụng quốc gia, phân nhóm nợ 1-5 theo mức độ quá hạn.',
  GDBĐ: 'Đăng ký quyền nhận thế chấp/cầm cố với cơ quan có thẩm quyền để có hiệu lực đối kháng bên thứ ba.',
  TSĐB: 'Tài sản khách đưa ra để thế chấp/cầm cố cho khoản vay.',
};

const TERM_KEYS = Object.keys(TERM_LABEL);

// tìm thuật ngữ khớp NGUYÊN TỪ trong tên chỉ tiêu (word-boundary — tránh khớp giữa từ khác).
export function findTerm(name: string): string | null {
  for (const k of TERM_KEYS) {
    if (new RegExp(`\\b${k}\\b`).test(name)) return k;
  }
  return null;
}

// tên CHỈ chứa thuật ngữ trần (vd "DSCR" hoặc "DSCR (...)") → an toàn thay nguyên cụm.
// Tên có câu chữ khác quanh thuật ngữ (agent tự soạn) → GIỮ NGUYÊN, tránh mangle câu lạ (N3).
export function isBareTerm(name: string, term: string): boolean {
  return new RegExp(`^${term}(\\s*\\(.*\\))?$`).test(name.trim());
}

export function termLabel(raw: string, persona: Persona): string {
  if (persona === 'bank') return raw;
  return TERM_LABEL[raw] ?? raw;
}

export function termExplain(raw: string): string | undefined {
  return TERM_EXPLAIN[raw];
}

/**
 * Một dòng tool ở CỬA KHÁCH nên hiện chữ gì — `null` = KHÔNG ĐƯỢC HIỆN.
 *
 * Fail-closed có chủ ý: chưa có nhãn Việt duyệt cho tool đó thì ẩn hẳn dòng, KHÔNG hiện tên thô và
 * cũng KHÔNG tự chế nhãn mới (câu chữ hướng-ra-khách là thẩm quyền team-lead). Đây đúng ca tester
 * bắt được: `present_form` chưa có trong glossary ⇒ trước đây rơi vào fallback `?? raw` và lọt ra
 * màn khách nguyên tên hàm.
 */
export function customerToolText(rawTool: string): string | null {
  const name = parseMcpTool(rawTool).displayName; // strip `mcp__banking_x__` nếu có
  return hasToolLabel(name) ? toolLabel(name) : null;
}
