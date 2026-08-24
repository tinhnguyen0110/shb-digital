// Tách từ `types.ts` (S27 T27-1) — refactor THUẦN: nội dung + comment giữ NGUYÊN VĂN,
// chỉ đổi chỗ ở. Đường import cũ `from '../types'` không đổi (barrel ở types/index.ts).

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
