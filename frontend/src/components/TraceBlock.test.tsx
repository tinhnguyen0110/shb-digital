// TraceBlock.test.tsx — khối trace (F1) + UX-3: running→expand, done→summary collapse.
import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import { TraceBlock } from './TraceBlock';
import { customerToolText } from '../glossary';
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

  // ── P2c: ẩn reasoning với khách (cờ cũ `hideReasoning` gộp vào `persona` — S30 T30-1) ──
  it('P2c: khách → ẨN thinking, chỉ tool-call; đếm chỉ tool', () => {
    render(<TraceBlock items={items} running persona="customer" />); // running → expand
    expect(screen.queryByText('cân nhắc DSCR')).not.toBeInTheDocument(); // 🧠 thinking ẩn
    expect(screen.getByText('Thẩm định tín dụng')).toBeInTheDocument(); // tool-call hiện, NHÃN VIỆT
    expect(screen.getByText(/2 bước/)).toBeInTheDocument(); // chỉ 2 tool (bỏ 1 thinking)
  });

  it('P2c: cửa ngân hàng → thấy FULL cả thinking', () => {
    render(<TraceBlock items={items} running />);
    expect(screen.getByText('cân nhắc DSCR')).toBeInTheDocument(); // thinking hiện
    expect(screen.getByText(/3 bước/)).toBeInTheDocument();
  });

  it('P2c: khách + toàn thinking → items rỗng sau filter → KHÔNG render (không khối trống)', () => {
    const onlyThink: TraceItem[] = [{ kind: 'thinking', id: 'x', task_id: null, text: 'nghĩ' }];
    const { container } = render(<TraceBlock items={onlyThink} running persona="customer" />);
    expect(container.querySelector('[data-testid=trace-block]')).toBeNull();
  });
});

// ── S30 T30-1 (FAIL tester): tên tool thô + badge MCP lọt ra màn khách ────────────────────────
// Tester đo được trên hệ thật: khách bấm "Diễn tiến đội" → thấy `present_form` (code font) + badge
// "MCP" kèm tooltip giải thích giao thức. Bộ test này khoá cả HAI CHIỀU: khách sạch, ngân hàng đủ.
describe('T30-1 — cửa khách không thấy tên tool thô / badge MCP', () => {
  const mapped: TraceItem[] = [{ kind: 'tool', id: 'a', task_id: null, tool: 'cust_search', summary: 'customer_id=C001' }];
  // Fixture "chưa có nhãn" phải là tên KHÔNG BAO GIỜ có trong glossary. Bản đầu tao dùng
  // `present_form` — rồi team-lead cấp nhãn cho nó (S30) và 4 test đỏ. Test đỏ ĐÚNG LÝ DO (dữ liệu
  // đổi, không phải logic hỏng), nhưng bài học: fixture cho nhánh "thiếu" đừng lấy dữ liệu THẬT
  // đang chờ được bổ sung — lấy tên tổng hợp, nó mới bền.
  const unmapped: TraceItem[] = [{ kind: 'tool', id: 'b', task_id: null, tool: 'tool_khong_bao_gio_co_nhan', summary: 'x=1' }];

  it('customerToolText: có nhãn duyệt → trả nhãn Việt; CHƯA có → null (fail-closed)', () => {
    expect(customerToolText('cust_search')).toBe('Tìm khách hàng');
    expect(customerToolText('mcp__banking_credit__cust_get')).toBe('Tra hồ sơ khách hàng'); // strip prefix MCP
    expect(customerToolText('tool_la_hoac_moi_them')).toBeNull();
    // 3 nhãn team-lead cấp ở S30 (T30-1) — khoá NGUYÊN VĂN: đây là chữ KHÁCH ĐỌC, ai đổi phải qua
    // team-lead chứ không sửa lặng lẽ trong lúc refactor. `present_form` chính là ca tester bắt.
    expect(customerToolText('present_form')).toBe('Mở biểu mẫu hồ sơ');
    expect(customerToolText('purpose_resolve')).toBe('Xác định mục đích vay');
    expect(customerToolText('ops_my_applications')).toBe('Tra cứu hồ sơ vay của quý khách');
  });

  it('khách: tool CÓ nhãn → hiện nhãn Việt, KHÔNG tên thô, KHÔNG badge MCP, KHÔNG tham số thô', () => {
    render(<TraceBlock items={mapped} running persona="customer" />);
    expect(screen.getByText('Tìm khách hàng')).toBeInTheDocument();
    expect(screen.queryByText('cust_search')).not.toBeInTheDocument();
    expect(screen.queryByTestId('mcp-badge')).not.toBeInTheDocument();
    expect(screen.queryByText(/customer_id=C001/)).not.toBeInTheDocument(); // tham số thô = chuỗi nội bộ
  });

  it('khách: tool CHƯA có nhãn → ẩn CẢ DÒNG, không rơi về tên thô', () => {
    const { container } = render(<TraceBlock items={unmapped} running persona="customer" />);
    expect(container.textContent).not.toMatch(/tool_khong_bao_gio_co_nhan/);
    expect(container.querySelector('[data-testid=trace-block]')).toBeNull(); // rỗng sau lọc → không khối trống
  });

  it('CHỨNG DƯƠNG — cửa ngân hàng GIỮ NGUYÊN tên tool thô + badge MCP + tham số', () => {
    render(<TraceBlock items={[...mapped, ...unmapped]} running />);
    expect(screen.getByText('cust_search')).toBeInTheDocument();
    expect(screen.getByText('tool_khong_bao_gio_co_nhan')).toBeInTheDocument();
    expect(screen.getAllByTestId('mcp-badge').length).toBeGreaterThan(0);
    expect(screen.getByText(/customer_id=C001/)).toBeInTheDocument();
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
