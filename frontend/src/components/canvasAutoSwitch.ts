// canvasAutoSwitch.ts — UX-2: quyết định TỰ MỞ tab "Công việc" khi card MỚI đổ về.
// CHỌN-LỌC (architect chốt 19/7, 2 trục bổ nhau):
//  · TYPE: NON_SWITCH={checklist} → không kéo màn. Còn lại (form/approval/document/metric/options/
//    timeline/case_file) switch (giữ gốc FIX-1: kết-quả PHẢI mở cho user thấy).
//  · FREQUENCY: switch TỐI ĐA 1 lần/turn (turn-window = user gửi → teamWorking false). Card sau trong
//    turn chỉ scroll+flash, KHÔNG kéo user từ lobby về nữa (họ chủ động quay lobby = muốn xem 3D).
//  Grace 10s + seen-ids + epoch chồng lên. Pure → test data-in→out.
import type { Card } from '../types';

// loại card KHÔNG kéo màn (phụ trợ). Sếp chỉnh cut-line → đổi SET này (1 dòng).
export const NON_SWITCH_TYPES = new Set(['checklist']);

// card đủ điều kiện KÉO MÀN: có id + type ∉ NON_SWITCH. (scroll+flash vẫn áp cho mọi card mới.)
export function shouldCardSwitch(card: Card): boolean {
  return !!(card && card.id) && !NON_SWITCH_TYPES.has(card.type);
}

// card MỚI bất kỳ (có id) → dùng cho seed seen + scroll target (kể cả checklist: vẫn scroll nếu đang ở work).
export function isNewCard(card: Card): boolean {
  return !!(card && card.id);
}

// grace period: user vừa TỰ click tab trong 10s → KHÔNG cướp tab (đang xem Đội-làm-việc do chủ động).
export const GRACE_MS = 10_000;

export interface AutoSwitchDecision {
  switchToWork: boolean; // có nên switch sang tab 'work' không
  scrollToId: string | null; // card MỚI để scroll vào view + highlight (kể cả đang ở 'work' / checklist)
}

// Quyết định auto-switch. switchToWork khi TẤT CẢ: có card mới KÉO-MÀN (type∉NON_SWITCH) · không grace ·
// chưa ở work · CHƯA switch trong turn này (alreadySwitchedThisTurn=false). scrollToId = card mới NHẤT
// bất kỳ (kể cả checklist → vẫn scroll khi đang ở work). lastManualClickMs=0 → qua grace (first-form).
export function shouldAutoSwitch(
  currentTab: 'lobby' | 'work',
  seenIds: Set<string>,
  cards: Card[],
  lastManualClickMs: number,
  nowMs: number,
  alreadySwitchedThisTurn: boolean,
): AutoSwitchDecision {
  const list = Array.isArray(cards) ? cards : [];
  // card MỚI (id chưa seen) — mọi loại (để scroll). Lọc riêng loại KÉO-MÀN để quyết switch.
  const fresh = list.filter((c) => isNewCard(c) && !seenIds.has(c.id));
  if (fresh.length === 0) return { switchToWork: false, scrollToId: null };

  const newest = [...fresh].sort((a, b) => (a.ts ?? '').localeCompare(b.ts ?? '')).at(-1)!;
  const inGrace = lastManualClickMs > 0 && (nowMs - lastManualClickMs) < GRACE_MS;
  // có card mới nào ĐỦ ĐIỀU KIỆN kéo màn (type∉NON_SWITCH)?
  const hasSwitchable = fresh.some((c) => shouldCardSwitch(c));

  return {
    switchToWork: hasSwitchable && !inGrace && currentTab !== 'work' && !alreadySwitchedThisTurn,
    scrollToId: newest.id, // scroll card mới nhất (mọi loại — checklist vẫn scroll nếu đang ở work)
  };
}
