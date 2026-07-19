// TraceBlock.test.tsx — khối trace (F1) + UX-3: running→expand, done→summary collapse.
import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import { TraceBlock } from './TraceBlock';
import { summarizeTurn } from './turnSummary';
import type { OrchTask, TraceItem } from '../types';

const items: TraceItem[] = [
  { kind: 'thinking', id: 'th1', task_id: null, text: 'cân nhắc DSCR' },
  { kind: 'tool', id: 'tc1', task_id: null, tool: 'orch_dispatch', summary: 'role=credit' },
  { kind: 'tool', id: 'tc2', task_id: 't1', tool: 'credit_assess', summary: 'C001 5 tỷ' },
];
const doneTasks: OrchTask[] = [
  { id: 't1', conv_id: 'c', role: 'credit', title: 'Thẩm định', status: 'done', started_at: '2026-07-19T10:00:00', ended_at: '2026-07-19T10:00:08' },
  { id: 't2', conv_id: 'c', role: 'legal', title: 'Pháp lý', status: 'done', started_at: '2026-07-19T10:00:02', ended_at: '2026-07-19T10:00:10' },
];

describe('TraceBlock', () => {
  it('rỗng → KHÔNG render (không khối trống)', () => {
    const { container } = render(<TraceBlock items={[]} />);
    expect(container.querySelector('[data-testid=trace-block]')).toBeNull();
  });

  it('mặc định THU GỌN — hiện tổng, không hiện dòng chi tiết', () => {
    render(<TraceBlock items={items} />);
    expect(screen.getByText(/3 bước/)).toBeInTheDocument();
    expect(screen.getByText(/🔧 2/)).toBeInTheDocument();
    expect(screen.getByText(/🧠 1/)).toBeInTheDocument();
    // chưa mở → chi tiết ẩn
    expect(screen.queryByText('cân nhắc DSCR')).not.toBeInTheDocument();
    expect(screen.queryByText('credit_assess')).not.toBeInTheDocument();
  });

  it('click mở → hiện dòng thinking + tool', () => {
    render(<TraceBlock items={items} />);
    fireEvent.click(screen.getByRole('button', { expanded: false }));
    expect(screen.getByText('cân nhắc DSCR')).toBeInTheDocument();
    expect(screen.getByText('orch_dispatch')).toBeInTheDocument();
    expect(screen.getByText('credit_assess')).toBeInTheDocument();
  });

  it('actor: task_id null → Main; có taskRole → tên role', () => {
    render(<TraceBlock items={items} taskRole={(id) => (id === 't1' ? 'credit' : undefined)} />);
    fireEvent.click(screen.getByRole('button'));
    expect(screen.getAllByText('Main').length).toBeGreaterThan(0); // thinking + orch_dispatch task_id null
    expect(screen.getByText('Tín dụng')).toBeInTheDocument(); // credit_assess task t1
  });

  it('toggle 2 lần → đóng lại', () => {
    render(<TraceBlock items={items} />);
    const btn = screen.getByRole('button');
    fireEvent.click(btn);
    expect(screen.getByText('cân nhắc DSCR')).toBeInTheDocument();
    fireEvent.click(btn);
    expect(screen.queryByText('cân nhắc DSCR')).not.toBeInTheDocument();
  });

  // ── UX-3: collapse-khi-xong ──
  it('UX-3: running=true → auto-EXPAND (hiện live full, sân khấu demo)', () => {
    render(<TraceBlock items={items} running tasks={doneTasks} />);
    expect(screen.getByText('credit_assess')).toBeInTheDocument(); // mở sẵn khi chạy
  });

  it('UX-3: running=false + có task → collapse SUMMARY "✓ N việc · roles · thời gian"', () => {
    render(<TraceBlock items={items} running={false} tasks={doneTasks} />);
    expect(screen.getByTestId('trace-summary')).toHaveTextContent('✓ 2 việc');
    expect(screen.getByText(/Tín dụng/)).toBeInTheDocument();
    expect(screen.getByText(/Pháp chế|Pháp lý/)).toBeInTheDocument();
    expect(screen.getByText(/10\.0s/)).toBeInTheDocument(); // wall-clock: max end 10:00:10 − min start 10:00:00 = 10s
    expect(screen.queryByText('credit_assess')).not.toBeInTheDocument(); // collapsed
  });

  it('UX-3: click summary → expand xem lại chi tiết', () => {
    render(<TraceBlock items={items} running={false} tasks={doneTasks} />);
    fireEvent.click(screen.getByRole('button'));
    expect(screen.getByText('credit_assess')).toBeInTheDocument();
  });

  it('UX-3: 0 task (Main trả thẳng) → KHÔNG "✓ 0 việc", fallback "N bước"', () => {
    render(<TraceBlock items={items} running={false} tasks={[]} />);
    expect(screen.queryByTestId('trace-summary')).not.toBeInTheDocument();
    expect(screen.getByText(/3 bước/)).toBeInTheDocument();
  });

  // ── P2c: ẩn reasoning với khách ──
  it('P2c: hideReasoning (khách) → ẨN thinking, chỉ tool-call; đếm chỉ tool', () => {
    render(<TraceBlock items={items} running hideReasoning />); // running → expand
    expect(screen.queryByText('cân nhắc DSCR')).not.toBeInTheDocument(); // 🧠 thinking ẩn
    expect(screen.getByText('credit_assess')).toBeInTheDocument(); // tool-call hiện
    expect(screen.getByText(/2 bước/)).toBeInTheDocument(); // chỉ 2 tool (bỏ 1 thinking)
  });

  it('P2c: admin (hideReasoning=false) → thấy FULL cả thinking', () => {
    render(<TraceBlock items={items} running />);
    expect(screen.getByText('cân nhắc DSCR')).toBeInTheDocument(); // thinking hiện
    expect(screen.getByText(/3 bước/)).toBeInTheDocument();
  });

  it('P2c: khách + toàn thinking → items rỗng sau filter → KHÔNG render (không khối trống)', () => {
    const onlyThink: TraceItem[] = [{ kind: 'thinking', id: 'x', task_id: null, text: 'nghĩ' }];
    const { container } = render(<TraceBlock items={onlyThink} running hideReasoning />);
    expect(container.querySelector('[data-testid=trace-block]')).toBeNull();
  });
});

describe('summarizeTurn', () => {
  it('count + roles unique + wall-clock duration', () => {
    const s = summarizeTurn(doneTasks);
    expect(s.count).toBe(2);
    expect(s.roles).toEqual(['Tín dụng', 'Pháp chế']);
    expect(s.durationMs).toBe(10_000); // max end 10:00:10 - min start 10:00:00
  });
  it('thiếu timestamp → durationMs null (không NaN/bịa)', () => {
    const s = summarizeTurn([{ id: 't', conv_id: 'c', role: 'credit', title: 'x', status: 'done' }]);
    expect(s.durationMs).toBeNull();
    expect(s.count).toBe(1);
  });
  it('rỗng → count 0', () => {
    expect(summarizeTurn([]).count).toBe(0);
  });
});
