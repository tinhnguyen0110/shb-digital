// lobbyBubbles.test.ts — LOBBY-1: computeBubbles (newest-wins array-order+status, cắt chuỗi, defensive).
import { describe, it, expect } from 'vitest';
import { computeBubbles, latestActivityText } from './lobbyBubbles';
import type { OrchTask, TraceItem } from '../types';

const noRole = () => undefined;
const creditRole = (id: string) => (id === 't1' ? 'credit' : undefined);

function task(over: Partial<OrchTask>): OrchTask {
  return { id: 't1', conv_id: 'c', role: 'credit', title: 'Thẩm định', status: 'running', ...over };
}

describe('computeBubbles', () => {
  it('task running + tool-call → "⚙ <tool>" (tool cuối thắng)', () => {
    const tasks = [task({ id: 't1', role: 'credit', status: 'running' })];
    const trace: TraceItem[] = [
      { kind: 'tool', id: '1', task_id: 't1', tool: 'cust_get' },
      { kind: 'tool', id: '2', task_id: 't1', tool: 'credit_assess' }, // mới nhất
    ];
    expect(computeBubbles(tasks, trace).credit).toBe('⚙ credit_assess');
  });

  it('task running chưa có tool → "📋 <title>"', () => {
    expect(computeBubbles([task({ role: 'legal', title: 'Kiểm pháp lý', status: 'queued' })], []).legal).toBe('📋 Kiểm pháp lý');
  });

  it('task done → "✓ Xong" (terminal thắng tool)', () => {
    const tasks = [task({ id: 't1', role: 'credit', status: 'done' })];
    const trace: TraceItem[] = [{ kind: 'tool', id: '1', task_id: 't1', tool: 'credit_assess' }];
    expect(computeBubbles(tasks, trace).credit).toBe('✓ Xong — bàn giao MAIN');
  });

  it('task failed → "⚠ Gặp lỗi"', () => {
    expect(computeBubbles([task({ role: 'ops', status: 'failed' })], []).ops).toBe('⚠ Gặp lỗi');
  });

  it('MAIN dispatch → "📨 Giao việc: <role>" (parse role từ summary)', () => {
    const trace: TraceItem[] = [{ kind: 'tool', id: 'd', task_id: null, tool: 'orch_dispatch', summary: 'role=credit, C001' }];
    expect(computeBubbles([], trace).planner).toBe('📨 Giao việc: Tín dụng');
  });

  it('MAIN dispatch không parse được role → "📨 Điều phối"', () => {
    const trace: TraceItem[] = [{ kind: 'tool', id: 'd', task_id: null, tool: 'orch_dispatch', summary: 'xyz' }];
    expect(computeBubbles([], trace).planner).toBe('📨 Điều phối');
  });

  it('không dispatch → không có planner key', () => {
    expect(computeBubbles([], []).planner).toBeUndefined();
  });

  it('text dài → cắt ≤40 + ellipsis', () => {
    const long = 'Thẩm định tín dụng doanh nghiệp Gỗ Việt Phát khoản vay 5 tỷ mở rộng xưởng sản xuất';
    const r = computeBubbles([task({ role: 'credit', title: long, status: 'queued' })], []).credit;
    expect(r.length).toBeLessThanOrEqual(42); // "📋 " + 40 + "…" ~ chấp nhận icon prefix
    expect(r.endsWith('…')).toBe(true);
  });

  it('mỗi role → task MỚI NHẤT của role đó (array-order)', () => {
    const tasks = [
      task({ id: 't1', role: 'credit', status: 'done' }),
      task({ id: 't2', role: 'credit', status: 'running', title: 'Ca 2' }), // mới hơn → thắng
    ];
    expect(computeBubbles(tasks, []).credit).toBe('📋 Ca 2');
  });

  it('rỗng/xấu → {} an toàn (không crash)', () => {
    expect(computeBubbles([], [])).toEqual({});
    // @ts-expect-error defensive
    expect(computeBubbles(null, null)).toEqual({});
  });
});

describe('latestActivityText (FIX-2)', () => {
  it('tool-call mới nhất → "<Role> · ⚙ <tool>"', () => {
    const trace: TraceItem[] = [
      { kind: 'tool', id: '1', task_id: 't1', tool: 'cust_get' },
      { kind: 'tool', id: '2', task_id: 't1', tool: 'credit_assess' }, // mới nhất
    ];
    expect(latestActivityText([], trace, creditRole)).toBe('Tín dụng · ⚙ credit_assess');
  });

  it('tool-call task_id null (MAIN) → "Điều phối · ⚙ <tool>" (contract)', () => {
    const trace: TraceItem[] = [{ kind: 'tool', id: 'd', task_id: null, tool: 'orch_dispatch' }];
    expect(latestActivityText([], trace, noRole)).toBe('Điều phối · ⚙ orch_dispatch');
  });

  it('contract §2: chưa tool nhưng CÓ thinking → "<Role> · đang phân tích…" (chỉ tồn tại, KHÔNG text — P2c)', () => {
    const trace: TraceItem[] = [{ kind: 'thinking', id: 'th', task_id: 't1', text: 'LUẬT CỨNG nội bộ luật 9…' }];
    const r = latestActivityText([], trace, creditRole);
    expect(r).toBe('Tín dụng · đang phân tích…');
    expect(r).not.toContain('LUẬT'); // KHÔNG lộ nội dung reasoning
  });

  it('thinking task_id null (MAIN nghĩ) → "Điều phối · đang phân tích…"', () => {
    const trace: TraceItem[] = [{ kind: 'thinking', id: 'th', task_id: null, text: 'x' }];
    expect(latestActivityText([], trace, noRole)).toBe('Điều phối · đang phân tích…');
  });

  it('toolcall THẮNG thinking (ưu tiên trên)', () => {
    const trace: TraceItem[] = [
      { kind: 'thinking', id: 'th', task_id: 't1', text: 'nghĩ' },
      { kind: 'tool', id: 'tc', task_id: 't1', tool: 'credit_assess' },
    ];
    expect(latestActivityText([], trace, creditRole)).toBe('Tín dụng · ⚙ credit_assess');
  });

  it('chỉ task running (chưa tool/thinking) → "<Role> · <title>"', () => {
    const tasks: OrchTask[] = [{ id: 't1', conv_id: 'c', role: 'legal', title: 'đang thẩm định', status: 'running' }];
    expect(latestActivityText(tasks, [], noRole)).toBe('Pháp chế · đang thẩm định');
  });

  it('FIX-3: task queued chưa started → "<Role> · đã nhận việc…"', () => {
    const tasks: OrchTask[] = [{ id: 't1', conv_id: 'c', role: 'credit', title: 'Thẩm định', status: 'queued', started_at: null }];
    expect(latestActivityText(tasks, [], noRole)).toBe('Tín dụng · đã nhận việc…');
  });

  it('rỗng → fallback "Đội đang xử lý…" (không NaN/crash)', () => {
    expect(latestActivityText([], [], noRole)).toBe('Đội đang xử lý…');
    // @ts-expect-error defensive
    expect(latestActivityText(null, null, noRole)).toBe('Đội đang xử lý…');
  });
});

// ── S30 T30-1: hai chỗ RÒ RỈ tên tool thô ra màn khách mà FAIL gốc chưa nêu ────────────────────
// Cả hai nằm trên ĐƯỜNG MẶC ĐỊNH (không cần bấm mở gì) nên hở hơn chỗ tester bắt:
//   1. dòng ticker ActivityBubble trong chat  → `Pháp chế · ⚙ present`  (bắt được qua ảnh chụp)
//   2. bong bóng nổi trên đầu agent ở lobby 3D → `⚙ credit_assess`
describe('T30-1 — tên tool thô ở ticker + bong bóng lobby (cửa khách)', () => {
  const trToolMapped: TraceItem[] = [{ kind: 'tool', id: 'x', task_id: 't1', tool: 'credit_assess', summary: 'C001' }];
  // tên tổng hợp, KHÔNG dùng tool thật đang chờ được cấp nhãn (bài học: `present_form` được cấp
  // nhãn ở S30 làm đỏ 4 test dùng nó làm fixture "thiếu").
  const trToolUnmapped: TraceItem[] = [{ kind: 'tool', id: 'y', task_id: 't1', tool: 'tool_khong_bao_gio_co_nhan', summary: 'x=1' }];

  it('ticker — khách: nhãn Việt, KHÔNG tên thô, KHÔNG ⚙', () => {
    const s = latestActivityText([task({})], trToolMapped, creditRole, 'customer');
    expect(s).toContain('Thẩm định tín dụng');
    expect(s).not.toContain('credit_assess');
    expect(s).not.toContain('⚙');
  });

  it('ticker — khách + tool CHƯA có nhãn → câu chung, tuyệt đối không lộ tên hàm', () => {
    const s = latestActivityText([task({})], trToolUnmapped, creditRole, 'customer');
    expect(s).not.toContain('tool_khong_bao_gio_co_nhan');
    expect(s).toContain('đang xử lý');
  });

  it('ticker — CHỨNG DƯƠNG: cửa ngân hàng vẫn "⚙ <tên tool thô>" như cũ', () => {
    const s = latestActivityText([task({})], trToolMapped, creditRole);
    expect(s).toContain('⚙ credit_assess');
  });

  it('bong bóng lobby — khách: nhãn Việt; chưa có nhãn → rơi về TÊN VIỆC, không phải tên tool', () => {
    expect(computeBubbles([task({})], trToolMapped, 'customer').credit).toBe('⚙ Thẩm định tín dụng');
    const b = computeBubbles([task({ title: 'Kiểm pháp lý' })], trToolUnmapped, 'customer').credit;
    expect(b).not.toContain('tool_khong_bao_gio_co_nhan');
    expect(b).toBe('📋 Kiểm pháp lý');
  });

  it('bong bóng lobby — CHỨNG DƯƠNG: cửa ngân hàng giữ nguyên tên tool thô', () => {
    expect(computeBubbles([task({})], trToolMapped).credit).toBe('⚙ credit_assess');
  });
});
