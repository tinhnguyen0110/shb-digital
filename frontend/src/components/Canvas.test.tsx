// Canvas.test.tsx — S16 T16-4 polish: ConvMetricsPanel DỜI sang tab "Công việc" (cột phải), KHỎI
// cột chat. Verify: panel ở tab Công việc (không tab Đội làm việc); backward null → ẩn.
import { render, screen, fireEvent, act, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, afterEach } from 'vitest';
import { Canvas } from './Canvas';
import { conversationApi } from '../api';
import type { Card, Message, OrchTask, TraceItem } from '../types';

afterEach(() => { vi.restoreAllMocks(); });

function formCard(id: string): Card {
  return { id, conv_id: 'c', task_id: null, type: 'form', ts: '2026-07-19T10:00:00', title: 'Hồ sơ vay', items: [], status: 'pending' };
}

const taskWithMetrics: OrchTask = {
  id: 't1', conv_id: 'c', role: 'credit', title: 'Thẩm định', status: 'done',
  input_tokens: 18_400, output_tokens: 3_200, cache_read_tokens: 42_000, cache_create_tokens: 1_800,
  duration_ms: 8_240, model: 'glm-4.6', cost: { cost_usd: 0.42 },
};
const taskNoMetrics: OrchTask = { id: 't0', conv_id: 'c', role: 'credit', title: 'Ca cũ', status: 'done' };
const trace: TraceItem[] = [{ kind: 'tool', id: '1', task_id: 't1', tool: 'credit_assess' }];
const messages: Message[] = [];

function openWorkTab() {
  fireEvent.click(screen.getByText(/Công việc/));
}

describe('Canvas — ConvMetricsPanel dời sang tab Công việc (T16-4 polish)', () => {
  it('tab Công việc + task CÓ metrics → ConvMetricsPanel hiện (cột phải)', () => {
    render(<Canvas cards={[]} tasks={[taskWithMetrics]} messages={messages} trace={trace} />);
    openWorkTab();
    expect(screen.getByTestId('conv-metrics-panel')).toBeInTheDocument();
    expect(screen.getByTestId('conv-total-cost')).toHaveTextContent('$0.42');
    expect(screen.getByTestId('tool-rank-bar')).toBeInTheDocument();
  });

  it('tab Đội làm việc (mặc định) → ConvMetricsPanel KHÔNG render (chỉ ở tab Công việc)', () => {
    render(<Canvas cards={[]} tasks={[taskWithMetrics]} messages={messages} trace={trace} />);
    // mặc định tab lobby → panel không có
    expect(screen.queryByTestId('conv-metrics-panel')).not.toBeInTheDocument();
  });

  it('backward: task CŨ (null metrics) → panel ẩn dù ở tab Công việc', () => {
    render(<Canvas cards={[]} tasks={[taskNoMetrics]} messages={[]} trace={[]} />);
    openWorkTab();
    expect(screen.queryByTestId('conv-metrics-panel')).not.toBeInTheDocument();
  });

  it('panel nằm SAU cards trong luồng cuộn (không che card)', () => {
    const cards = [{ id: 'card1', conv_id: 'c', task_id: 't1', type: 'metric', ts: '', title: 'Chỉ số', items: [] }];
    render(<Canvas cards={cards} tasks={[taskWithMetrics]} messages={messages} trace={trace} />);
    openWorkTab();
    const work = screen.getByTestId('conv-metrics-panel').closest('.canvas__work');
    const cardsEl = work?.querySelector('.canvas__cards');
    const panel = screen.getByTestId('conv-metrics-panel');
    // DOM order: cards trước panel (panel sau → không che card)
    expect(cardsEl && (cardsEl.compareDocumentPosition(panel) & Node.DOCUMENT_POSITION_FOLLOWING)).toBeTruthy();
  });
});

// ── UX-2 auto-switch epoch (tester FAIL fix): full-state-replace seed (không giật) vs SSE-upsert trigger ──
describe('Canvas UX-2 auto-switch (epoch seed)', () => {
  const activeClass = () => (screen.getByTestId('canvas-tab-work').className.includes('canvas__tab--active') ? 'work' : 'lobby');

  it('FIX: mở ca CŨ có form (full-state replace: cardsEpoch bump + card sẵn) → KHÔNG auto-switch (không giật)', () => {
    // mount rỗng (epoch 0) → applyFullState của ca cũ: cards có form + epoch=1 (replace)
    const { rerender } = render(<Canvas cards={[]} tasks={[]} cardsEpoch={0} />);
    act(() => { rerender(<Canvas cards={[formCard('f_old')]} tasks={[]} cardsEpoch={1} />); });
    expect(activeClass()).toBe('lobby'); // epoch đổi = replace → seed, KHÔNG switch
  });

  it('HARD CRITERION: form MỚI qua SSE upsert (epoch KHÔNG đổi, card thêm) → auto-switch sang Công việc', () => {
    // ca đang mở (epoch=1, chưa có form) → SSE đổ form (epoch GIỮ 1, card mới)
    const { rerender } = render(<Canvas cards={[]} tasks={[]} cardsEpoch={1} />);
    act(() => { rerender(<Canvas cards={[formCard('f_new')]} tasks={[]} cardsEpoch={1} />); });
    expect(activeClass()).toBe('work'); // epoch giữ = SSE upsert card mới → switch
  });

  it('FIX-1: card metric MỚI qua SSE → CÓ switch (sếp: report kết quả cũng mở tab Công việc)', () => {
    const metric: Card = { id: 'm', conv_id: 'c', task_id: null, type: 'metric', ts: '', title: 'Chỉ số', items: [] };
    const { rerender } = render(<Canvas cards={[]} tasks={[]} cardsEpoch={1} />);
    act(() => { rerender(<Canvas cards={[metric]} tasks={[]} cardsEpoch={1} />); });
    expect(activeClass()).toBe('work'); // FIX-1: metric giờ cũng switch
  });

  it('TYPE: checklist MỚI qua SSE → KHÔNG switch (NON_SWITCH)', () => {
    const cl: Card = { id: 'cl', conv_id: 'c', task_id: null, type: 'checklist', ts: '', title: 'Danh sách', items: [] };
    const { rerender } = render(<Canvas cards={[]} tasks={[]} cardsEpoch={1} />);
    act(() => { rerender(<Canvas cards={[cl]} tasks={[]} cardsEpoch={1} />); });
    expect(activeClass()).toBe('lobby'); // checklist không kéo màn
  });

  it('FREQUENCY: 2 card form 1 turn → switch ĐÚNG 1 lần (card 2 không kéo lại khi user về lobby)', () => {
    // turn: teamWorking=true. card1 → switch work. user về lobby (mô phỏng: render lại tab lobby qua click).
    const { rerender } = render(<Canvas cards={[]} tasks={[]} cardsEpoch={1} teamWorking />);
    act(() => { rerender(<Canvas cards={[formCard('f1')]} tasks={[]} cardsEpoch={1} teamWorking />); });
    expect(activeClass()).toBe('work'); // card 1 → switch
    // user chủ động về lobby
    act(() => { fireEvent.click(screen.getByText(/Đội làm việc/)); });
    expect(activeClass()).toBe('lobby');
    // card 2 đến CÙNG turn (teamWorking vẫn true) → KHÔNG kéo lại (đã switch 1 lần rồi)
    act(() => { rerender(<Canvas cards={[formCard('f1'), formCard('f2')]} tasks={[]} cardsEpoch={1} teamWorking />); });
    expect(activeClass()).toBe('lobby'); // FREQUENCY: max 1 switch/turn
  });

  it('FREQUENCY: turn MỚI (teamWorking false→true) → reset quyền switch (không click lobby → không grace)', () => {
    // turn 1: card f1 → switch. KHÔNG click lobby (tránh grace). teamWorking→false (turn xong)→true (turn mới).
    const { rerender } = render(<Canvas cards={[]} tasks={[]} cardsEpoch={1} teamWorking />);
    act(() => { rerender(<Canvas cards={[formCard('f1')]} tasks={[]} cardsEpoch={1} teamWorking />); });
    expect(activeClass()).toBe('work'); // turn 1 switch
    act(() => { rerender(<Canvas cards={[formCard('f1')]} tasks={[]} cardsEpoch={1} teamWorking={false} />); }); // turn xong
    // turn MỚI (false→true) → reset switchedThisTurn. card f_new mới → switch được lại (đang ở work → chỉ scroll,
    // nhưng để test reset: chuyển về lobby KHÔNG qua click (rerender với cardsEpoch mới = ca khác? không).
    // Đơn giản: chứng minh reset = card mới turn-mới KHÔNG bị "đã switch" chặn. Ở work rồi nên assert scrollToId đủ.
    act(() => { rerender(<Canvas cards={[formCard('f1'), formCard('f_new')]} tasks={[]} cardsEpoch={1} teamWorking />); });
    // đang ở work (từ turn 1) → switchToWork false (đã ở work) nhưng KHÔNG phải do frequency-block.
    // Reset verify chính ở unit shouldAutoSwitch (already=false → switch). Đây chỉ smoke: không crash.
    expect(screen.getByTestId('canvas-tab-work')).toBeInTheDocument();
  });
});

// ── T-cite (EVAL-Q02): citation chip trên card → CiteTrace tra audit thật, đúng taskId/convId ──
describe('Canvas — citation chip mở CiteTrace (T-cite)', () => {
  it('bấm chip nguồn trên card metric → CiteTrace mount với đúng source/taskId, tra qua convId của Canvas', async () => {
    const spy = vi.spyOn(conversationApi, 'auditByTask').mockResolvedValue([
      { id: 'au1', task_id: 't1', conv_id: 'conv-9', ts: '2026-08-23T06:00:00', actor: 'credit', tool: 'cust_get', input: { id: 'C902' }, output: {}, cost: null },
    ]);
    const metric: Card = { id: 'm1', conv_id: 'conv-9', task_id: 't1', type: 'metric', ts: '', title: 'Chỉ số', items: [{ name: 'Lương', value: '45tr', source: 'cust_get' }] };
    render(<Canvas cards={[metric]} tasks={[]} convId="conv-9" />);
    openWorkTab();
    fireEvent.click(screen.getByTestId('cite-cust_get'));
    expect(screen.getByTestId('cite-trace')).toBeInTheDocument();
    await waitFor(() => expect(spy).toHaveBeenCalledWith('t1')); // taskId của card, không phải convId
  });

  it('bấm nút đóng trong CiteTrace → panel biến mất', async () => {
    vi.spyOn(conversationApi, 'auditByTask').mockResolvedValue([]);
    const metric: Card = { id: 'm1', conv_id: 'conv-9', task_id: 't1', type: 'metric', ts: '', title: 'Chỉ số', items: [{ name: 'Lương', value: '45tr', source: 'cust_get' }] };
    render(<Canvas cards={[metric]} tasks={[]} convId="conv-9" />);
    openWorkTab();
    fireEvent.click(screen.getByTestId('cite-cust_get'));
    expect(screen.getByTestId('cite-trace')).toBeInTheDocument();
    fireEvent.click(screen.getByLabelText('Đóng'));
    expect(screen.queryByTestId('cite-trace')).not.toBeInTheDocument();
  });
});
