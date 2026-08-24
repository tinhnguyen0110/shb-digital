// types/index.ts — shape khớp CONTRACT chung `docs/CONTRACT.md` (D-30, architect chốt S1) =
// bản thi hành gọn của SPEC §5/§9/§10/§11. BE define, FE ăn theo (1 codepath render).
// Đổi shape → sửa CONTRACT.md TRƯỚC. KHÔNG tự chế field ngoài CONTRACT.
//
// S27 T27-1 — `types.ts` 497 LOC đã tách theo DOMAIN. File này là BARREL: giữ nguyên đường import
// `from '../types'` cho toàn bộ 82 file đang dùng ⇒ refactor thuần, 0 chỗ gọi phải sửa, 0 assert
// phải đổi. Thêm shape mới thì bỏ vào ĐÚNG module domain rồi re-export ở đây, đừng nhét ngược
// vào barrel (barrel phình lại là quay về chỗ cũ).
//
// Bản đồ domain:
//   auth          — người dùng, phiên đăng nhập
//   conversation  — ca hội thoại: message · task · card · phiếu · full-state
//   sse           — envelope + các data-frame streaming + trace
//   admin         — Control Tower: audit row · approval row · provider/model · compare
//   api           — error envelope 4-field dùng chung
//   customer      — form intake + chuông thông báo (cửa khách)
//   stats         — stats/cost/assessment + sổ đối chiếu bóng
//   agentSurface  — tờ khai quyền ("cái lồng nhìn thấy được")
//   auditStory    — kể lại câu chuyện 1 hồ sơ/biên nhận

export type * from './auth';
export type * from './conversation';
export type * from './sse';
export type * from './admin';
export type * from './api';
export type * from './customer';
export type * from './stats';
export type * from './agentSurface';
export type * from './auditStory';
