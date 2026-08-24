// Tách từ `types.ts` (S27 T27-1) — refactor THUẦN: nội dung + comment giữ NGUYÊN VĂN,
// chỉ đổi chỗ ở. Đường import cũ `from '../types'` không đổi (barrel ở types/index.ts).

// ── Auth (CONTRACT §1 · D-56 persona) ──
// 'customer' = khách hàng (cửa khách, chat + agent tự duyệt khoản nhỏ); 'admin' = ngân hàng
// (duyệt khoản lớn, Control Tower); 'user' = nhân viên thường (giữ backward, không admin).
export type UserRole = 'customer' | 'user' | 'admin';

export interface AuthUser {
  username: string;
  role: UserRole;
  owner_id?: string | null; // D-56 — mã khách của account (customer); admin/user = null. Thiếu (server cũ) → null.
}

// POST /api/auth/login trả {token, user} + set cookie httponly shb_token.
export interface LoginResult {
  token: string;
  user: AuthUser;
}
