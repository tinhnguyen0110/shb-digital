// roles.ts — nhãn Việt-hoá role (dùng chung TaskBadge + App reason). Role ĐỘNG (CONTRACT §3):
// role lạ → trả raw, KHÔNG hardcode enum cứng. S1 chỉ thấy `credit`.
// P2b (giám khảo): BE dùng role='operations' (roles/operations/) — FE chỉ map 'ops' cũ → 'operations'
// lọt raw ra UI. Map CẢ HAI + đủ 4 role. Alias khác (banking_credit…) → strip ở tool-name (P2a), role
// ở đây là tên thuần từ task.role.
const ROLE_LABEL: Record<string, string> = {
  credit: 'Tín dụng',
  legal: 'Pháp chế',
  products: 'Sản phẩm',
  ops: 'Vận hành',
  operations: 'Vận hành', // P2b: BE gửi 'operations' đầy đủ
  planner: 'Main', // điều phối — nhất quán với Lobby3D/lobbyBubbles
  main: 'Main',
};

export function roleLabel(role: string): string {
  return ROLE_LABEL[role] ?? role;
}
