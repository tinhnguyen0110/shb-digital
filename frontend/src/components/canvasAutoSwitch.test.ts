// canvasAutoSwitch.test.ts — UX-2 chọn-lọc (architect chốt): TYPE (NON_SWITCH={checklist}) +
// FREQUENCY (max 1 switch/turn) + grace + seen-ids. jsdom không đo scrollIntoView → test QUYẾT ĐỊNH.
import { describe, it, expect } from 'vitest';
import { shouldAutoSwitch, shouldCardSwitch, isNewCard, NON_SWITCH_TYPES, GRACE_MS } from './canvasAutoSwitch';
import type { Card } from '../types';

function card(id: string, type: string, ts = '2026-07-19T10:00:00'): Card {
  return { id, conv_id: 'c', task_id: null, type, ts, title: 't', items: [] };
}
const NOW = 1_000_000;
// helper: chưa switch turn này (alreadySwitched=false)
const decide = (tab: 'lobby' | 'work', seen: Set<string>, cards: Card[], lastClick = 0, already = false) =>
  shouldAutoSwitch(tab, seen, cards, lastClick, NOW, already);

describe('shouldCardSwitch (TYPE)', () => {
  it('kết-quả/hành-động → true (form/approval/document/metric/options/timeline/case_file)', () => {
    for (const type of ['form', 'approval', 'document', 'metric', 'options', 'timeline', 'case_file']) {
      expect(shouldCardSwitch(card('a', type))).toBe(true);
    }
  });
  it('NON_SWITCH (checklist) → false (không kéo màn)', () => {
    expect(NON_SWITCH_TYPES.has('checklist')).toBe(true);
    expect(shouldCardSwitch(card('a', 'checklist'))).toBe(false);
  });
  it('không id → false', () => {
    expect(shouldCardSwitch({ ...card('', 'form'), id: '' })).toBe(false);
  });
});

describe('isNewCard', () => {
  it('mọi card có id → true (kể cả checklist — để scroll)', () => {
    expect(isNewCard(card('a', 'checklist'))).toBe(true);
    expect(isNewCard(card('a', 'form'))).toBe(true);
  });
});

describe('shouldAutoSwitch', () => {
  it('HARD CRITERION: first card, chưa click (lastClick=0) → switch', () => {
    const d = decide('lobby', new Set(), [card('f1', 'form')]);
    expect(d.switchToWork).toBe(true);
    expect(d.scrollToId).toBe('f1');
  });

  it('metric/options/timeline/case_file MỚI → switch (giữ gốc FIX-1)', () => {
    for (const type of ['metric', 'options', 'timeline', 'case_file', 'document', 'approval']) {
      expect(decide('lobby', new Set(), [card('x', type)]).switchToWork).toBe(true);
    }
  });

  it('TYPE: checklist MỚI → KHÔNG switch (nhưng vẫn scrollToId để scroll khi ở work)', () => {
    const d = decide('lobby', new Set(), [card('cl', 'checklist')]);
    expect(d.switchToWork).toBe(false);
    expect(d.scrollToId).toBe('cl'); // scroll vẫn áp
  });

  it('checklist + form cùng đến → CÓ switch (vì form đủ điều kiện)', () => {
    const cards = [card('cl', 'checklist', '2026-07-19T10:00:00'), card('f1', 'form', '2026-07-19T11:00:00')];
    expect(decide('lobby', new Set(), cards).switchToWork).toBe(true);
  });

  it('FREQUENCY: đã switch trong turn (already=true) → KHÔNG switch nữa (chỉ scroll)', () => {
    const d = decide('lobby', new Set(), [card('f2', 'form')], 0, true);
    expect(d.switchToWork).toBe(false);
    expect(d.scrollToId).toBe('f2'); // vẫn scroll
  });

  it('card đã SEEN → không switch', () => {
    expect(decide('lobby', new Set(['f1']), [card('f1', 'form')]).switchToWork).toBe(false);
  });

  it('grace (<10s) → không cướp tab', () => {
    expect(decide('lobby', new Set(), [card('f1', 'form')], NOW - (GRACE_MS - 1000)).switchToWork).toBe(false);
  });
  it('quá grace (>10s) → switch lại', () => {
    expect(decide('lobby', new Set(), [card('f1', 'form')], NOW - (GRACE_MS + 1000)).switchToWork).toBe(true);
  });

  it('đang Ở work → không switch nhưng vẫn scroll', () => {
    const d = decide('work', new Set(), [card('f1', 'form')]);
    expect(d.switchToWork).toBe(false);
    expect(d.scrollToId).toBe('f1');
  });

  it('nhiều card → scroll card ts mới nhất', () => {
    const cards = [card('old', 'form', '2026-07-19T09:00:00'), card('new', 'approval', '2026-07-19T11:00:00')];
    expect(decide('lobby', new Set(), cards).scrollToId).toBe('new');
  });

  it('rỗng → không switch', () => {
    expect(decide('lobby', new Set(), []).switchToWork).toBe(false);
  });
});
