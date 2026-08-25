// Tách từ `types.ts` (S27 T27-1) — refactor THUẦN: nội dung + comment giữ NGUYÊN VĂN,
// chỉ đổi chỗ ở. Đường import cũ `from '../types'` không đổi (barrel ở types/index.ts).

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

// ── Bản GỌN CHO KHÁCH (S28 T28-6) — GET /api/agent-surface/customer ─────────────────────────────
// Endpoint RIÊNG, khác hẳn bản admin: đây là phép chiếu allowlist tường minh (chốt S23) — chỉ câu
// tiếng Việt cho người thường, KHÔNG tên tool/bảng/test/mẫu-số. Shape đối chiếu response THẬT
// (curl phiên khách 25/8): guarantees[] chỉ có ĐÚNG `claim_vi`, không field nào khác.
export interface CustomerGuaranteeItem {
  claim_vi: string;
}
export interface CustomerGuaranteesResponse {
  generated_at: string;
  // 'approved' = câu chữ đã được duyệt. FE hiện KHÔNG rẽ nhánh theo field này (xem báo cáo T28-6):
  // chưa có chính sách cho trạng thái khác 'approved' — không tự chế policy cho bề mặt hướng-ra-khách.
  wording_status: string;
  guarantees: CustomerGuaranteeItem[];
}
