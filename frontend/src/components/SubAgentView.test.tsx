// SubAgentView.test.tsx — F2a: brief + trace (audit+live) + result + nút Huỷ theo status.
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { SubAgentView } from './SubAgentView';
import { conversationApi } from '../api';
import type { OrchTask, TraceItem, AuditRow } from '../types';

function task(status: OrchTask['status'], over: Partial<OrchTask> = {}): OrchTask {
  return { id: 't1', conv_id: 'c1', role: 'credit', title: 'Thẩm định DSCR C001', status, input: { customer_id: 'C001' }, ...over };
}

const auditRows: AuditRow[] = [
  { id: 'au1', task_id: 't1', conv_id: 'c1', ts: '', actor: 'credit', tool: 'cust_get', input: { customer_id: 'C001' }, output: {} },
];

beforeEach(() => {
  vi.restoreAllMocks();
  vi.spyOn(conversationApi, 'auditByTask').mockResolvedValue(auditRows);
});

describe('SubAgentView', () => {
  it('header role + brief + trace từ audit', async () => {
    render(<SubAgentView task={task('running')} liveTrace={[]} convId="c1" onBack={vi.fn()} />);
    expect(screen.getByText(/SUB Tín dụng/)).toBeInTheDocument();
    expect(screen.getByText('Thẩm định DSCR C001')).toBeInTheDocument();
    await waitFor(() => expect(screen.getByText('cust_get')).toBeInTheDocument()); // audit row
  });

  it('running → nút Huỷ hiện; done → ẩn', () => {
    const { rerender } = render(<SubAgentView task={task('running')} liveTrace={[]} convId="c1" onBack={vi.fn()} />);
    expect(screen.getByTestId('sub-cancel')).toBeInTheDocument();
    rerender(<SubAgentView task={task('done', { result: { dscr: 3.709 } })} liveTrace={[]} convId="c1" onBack={vi.fn()} />);
    expect(screen.queryByTestId('sub-cancel')).not.toBeInTheDocument();
  });

  it('bấm Huỷ → interruptTask(convId, task.id)', async () => {
    const spy = vi.spyOn(conversationApi, 'interruptTask').mockResolvedValue({ cancelled: true });
    render(<SubAgentView task={task('running')} liveTrace={[]} convId="c1" onBack={vi.fn()} />);
    fireEvent.click(screen.getByTestId('sub-cancel'));
    expect(spy).toHaveBeenCalledWith('c1', 't1');
  });

  it('live trace + audit merge (dedup toolcall theo id)', async () => {
    const live: TraceItem[] = [
      { kind: 'tool', id: 'au1', task_id: 't1', tool: 'cust_get' }, // trùng audit → dedup
      { kind: 'thinking', id: 'th1', task_id: 't1', text: 'cân nhắc DSCR' },
    ];
    render(<SubAgentView task={task('running')} liveTrace={live} convId="c1" onBack={vi.fn()} />);
    await waitFor(() => expect(screen.getByText('cust_get')).toBeInTheDocument());
    expect(screen.getByText('cân nhắc DSCR')).toBeInTheDocument();
    expect(screen.getAllByText('cust_get').length).toBe(1); // không nhân đôi
  });

  it('result render khi có', () => {
    render(<SubAgentView task={task('done', { result: { reason: 'DSCR đạt ngưỡng' } })} liveTrace={[]} convId="c1" onBack={vi.fn()} />);
    expect(screen.getByText(/DSCR đạt ngưỡng/)).toBeInTheDocument();
  });

  it('nút quay lại → onBack', () => {
    const onBack = vi.fn();
    render(<SubAgentView task={task('running')} liveTrace={[]} convId="c1" onBack={onBack} />);
    fireEvent.click(screen.getByLabelText('Quay lại'));
    expect(onBack).toHaveBeenCalled();
  });
});

// ── S30 T30-1: cửa khách BẤM ĐƯỢC vào màn này từ bảng việc → không được thấy chuỗi nội bộ ──────
// Cùng khuôn TraceBlock. Chấm cả hai chiều: khách sạch, ngân hàng đủ.
describe('SubAgentView — persona customer (T30-1)', () => {
  const withTrace = (tool: string): TraceItem[] => [{ kind: 'tool', id: 'tc9', task_id: 't1', tool, summary: '{"customer_id":"C001"}' }];

  it('khách: tool CÓ nhãn → nhãn Việt; KHÔNG tên thô, KHÔNG tham số JSON, KHÔNG JSON nhiệm vụ', async () => {
    vi.spyOn(conversationApi, 'auditByTask').mockResolvedValue([]);
    const { container } = render(
      <SubAgentView task={task('running')} liveTrace={withTrace('credit_assess')} convId="c1" onBack={vi.fn()} persona="customer" />,
    );
    await waitFor(() => expect(screen.getByText('Thẩm định tín dụng')).toBeInTheDocument());
    expect(container.textContent).not.toMatch(/credit_assess/);
    expect(container.textContent).not.toMatch(/customer_id/); // cả summary LẪN brief JSON
  });

  it('khách: tool CHƯA có nhãn → ẩn dòng, hiện ĐÚNG câu team-lead cấp (không phải "sub không ghi trace")', async () => {
    vi.spyOn(conversationApi, 'auditByTask').mockResolvedValue([]);
    const { container } = render(
      <SubAgentView task={task('done')} liveTrace={withTrace('tool_chua_co_nhan')} convId="c1" onBack={vi.fn()} persona="customer" />,
    );
    await waitFor(() => expect(screen.getByText(/không hiển thị với tài khoản khách hàng/)).toBeInTheDocument());
    expect(container.textContent).not.toMatch(/tool_chua_co_nhan/);
    expect(container.textContent).not.toMatch(/không ghi trace/); // câu khai nội bộ, sai sự thật với khách
  });

  it('khách: KẾT QUẢ chỉ hiện khi là CÂU lý do; object JSON → ẩn hẳn', async () => {
    vi.spyOn(conversationApi, 'auditByTask').mockResolvedValue([]);
    const reason = render(
      <SubAgentView task={task('failed', { result: { reason: 'Không lấy được hồ sơ CIC.' } })} liveTrace={[]} convId="c1" onBack={vi.fn()} persona="customer" />,
    );
    await waitFor(() => expect(screen.getByText(/Không lấy được hồ sơ CIC/)).toBeInTheDocument());
    reason.unmount();

    const json = render(
      <SubAgentView task={task('done', { result: { dscr: 3.709, lane: 'green' } })} liveTrace={[]} convId="c1" onBack={vi.fn()} persona="customer" />,
    );
    await waitFor(() => expect(screen.getByText(/DIỄN TIẾN/)).toBeInTheDocument());
    expect(json.container.textContent).not.toMatch(/3\.709/);
    expect(json.container.textContent).not.toMatch(/KẾT QUẢ/);
  });

  it('CHỨNG DƯƠNG: cửa ngân hàng GIỮ NGUYÊN tên tool thô + tham số + JSON kết quả', async () => {
    vi.spyOn(conversationApi, 'auditByTask').mockResolvedValue([]);
    const { container } = render(
      <SubAgentView task={task('done', { result: { dscr: 3.709 } })} liveTrace={withTrace('credit_assess')} convId="c1" onBack={vi.fn()} />,
    );
    await waitFor(() => expect(screen.getByText('credit_assess')).toBeInTheDocument());
    expect(container.textContent).toMatch(/customer_id/);
    expect(container.textContent).toMatch(/3\.709/);
  });
});
