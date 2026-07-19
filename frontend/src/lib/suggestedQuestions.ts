// suggestedQuestions.ts — CHIP-1 (demo-polish): câu hỏi gợi ý seed ở ca mới (click-là-chạy).
// Câu chữ FINAL (architect verify từng câu với data prod: loans/applications/wiki/notes query thật).
// Role thật CHỈ customer | admin (b001 = khách doanh nghiệp, cùng role customer; không có bộ banker/staff).
import type { UserRole } from '../types';

export const SUGGESTED_QUESTIONS = {
  // khách (customer) — c001 (L001 340tr) + b001 (L007 3 tỷ, dư 2 tỷ) dùng chung
  customer: [
    'Tôi muốn vay 300 triệu mua ô tô, thu nhập 25 triệu/tháng — có được không?',
    'Khoản vay hiện tại của tôi thế nào — dư nợ còn bao nhiêu, hàng tháng trả bao nhiêu?',
    'Có gói vay ưu đãi nào phù hợp với tôi không?',
    'Chương trình ưu đãi lãi suất Tết còn áp dụng không?',
  ],
  // cán bộ (admin) — thẩm định + tra cứu nghiệp vụ (trần nhóm · semantic notes · doc-graph)
  admin: [
    'Nhờ phòng Pháp chế kiểm tra trần dư nợ nhóm khách liên quan của B004 nếu vay thêm 5.000 tỷ',
    'Tìm trong ghi chú tương tác các khách từng quan tâm vay mua nhà',
    'Hồ sơ APP05 đã đủ điều kiện giải ngân chưa? Thẩm định giúp tôi',
    'Văn bản ưu đãi Tết 68 còn hiệu lực không? Nếu hết thì văn bản nào thay thế?',
  ],
} as const;

// role → bộ câu: customer (c001/b001) dùng bộ customer; admin dùng bộ admin.
// role 'user' (nếu server cũ trả) → coi như customer (fail-safe, không có bộ riêng).
export function questionsForRole(role: UserRole): readonly string[] {
  return role === 'admin' ? SUGGESTED_QUESTIONS.admin : SUGGESTED_QUESTIONS.customer;
}
