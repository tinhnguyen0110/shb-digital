// convStore.test.ts — S25 T25-4(3). Trọng tâm: TTL đếm từ LẦN CHẠM CUỐI, khoá tách theo apiBase,
// và localStorage hỏng thì degrade êm (mất trí nhớ reload) chứ KHÔNG làm hỏng cuộc trò chuyện.

import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest';
import { CONV_TTL_MS, clearConvId, loadConvId, saveConvId } from './convStore';

const T0 = 1_800_000_000_000;

beforeEach(() => localStorage.clear());
afterEach(() => { vi.restoreAllMocks(); localStorage.clear(); });

describe('convStore — nhớ ca qua reload', () => {
  it('lưu rồi đọc lại được trong TTL', () => {
    saveConvId('', 'conv-1', T0);
    expect(loadConvId('', T0 + 60_000)).toBe('conv-1');
  });

  it('quá TTL 30\' → null VÀ dọn luôn key (không để rác nằm mãi)', () => {
    saveConvId('', 'conv-1', T0);
    expect(loadConvId('', T0 + CONV_TTL_MS + 1)).toBeNull();
    // đã dọn: kể cả hỏi lại ở mốc còn hạn cũng không còn gì
    expect(loadConvId('', T0 + 1)).toBeNull();
  });

  it('đúng ngay biên TTL thì VẪN còn (không cắt sớm)', () => {
    saveConvId('', 'conv-1', T0);
    expect(loadConvId('', T0 + CONV_TTL_MS)).toBe('conv-1');
  });

  it('gia hạn: lưu lại với mốc mới → TTL tính từ lần chạm CUỐI, không phải lúc tạo ca', () => {
    saveConvId('', 'conv-1', T0);
    saveConvId('', 'conv-1', T0 + CONV_TTL_MS - 1_000); // chạm lại sát hạn
    // quá 30' so với lần TẠO nhưng chưa quá 30' so với lần CHẠM → phải còn
    expect(loadConvId('', T0 + CONV_TTL_MS + 1_000)).toBe('conv-1');
  });

  it('khoá TÁCH theo apiBase — 2 widget trỏ 2 backend không giẫm ca của nhau', () => {
    saveConvId('https://a.test', 'conv-a', T0);
    saveConvId('https://b.test', 'conv-b', T0);
    expect(loadConvId('https://a.test', T0)).toBe('conv-a');
    expect(loadConvId('https://b.test', T0)).toBe('conv-b');
    expect(loadConvId('', T0)).toBeNull(); // same-origin là khoá thứ ba, không dính 2 cái trên
  });

  it('clear → quên hẳn', () => {
    saveConvId('', 'conv-1', T0);
    clearConvId('');
    expect(loadConvId('', T0)).toBeNull();
  });

  it('chưa lưu gì → null (không nổ)', () => {
    expect(loadConvId('', T0)).toBeNull();
  });

  it('dữ liệu hỏng trong localStorage → null, KHÔNG ném ra ngoài', () => {
    localStorage.setItem('shb-embed:conv:same-origin', '{{{không phải json');
    expect(loadConvId('', T0)).toBeNull();
    localStorage.setItem('shb-embed:conv:same-origin', JSON.stringify({ convId: 123, ts: 'x' }));
    expect(loadConvId('', T0)).toBeNull();
    localStorage.setItem('shb-embed:conv:same-origin', JSON.stringify({ convId: '', ts: T0 }));
    expect(loadConvId('', T0)).toBeNull();
  });

  it('localStorage NÉM (private mode/bị chặn) → load trả null, save không ném ra ngoài', () => {
    vi.spyOn(Storage.prototype, 'getItem').mockImplementation(() => { throw new Error('blocked'); });
    vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => { throw new Error('quota'); });
    expect(loadConvId('', T0)).toBeNull();
    expect(() => saveConvId('', 'conv-1', T0)).not.toThrow(); // mất trí nhớ thì chịu, KHÔNG được vỡ widget
  });
});
