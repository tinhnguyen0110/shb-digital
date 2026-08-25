// surfaceVisibility.test.tsx — S28 T28-7: khách KHÔNG thấy số liệu vận hành; admin/RM thấy Y NGUYÊN.
//
// Cách viết test này có chủ đích: mỗi ô "ẩn" đều đi kèm ô "hiện" ở vai khác trên CÙNG dữ liệu.
// Lý do: một test chỉ assert "không có 💰" sẽ PASS cả khi component vỡ, khi fixture thiếu metrics,
// hay khi testid bị đổi tên — tức là pass vì lý do sai. Cặp hiện/ẩn là chứng dương: nếu vai admin
// KHÔNG thấy thì fixture/dựng cảnh hỏng, không phải "ẩn thành công".
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, afterEach } from 'vitest';
import { showOpsTelemetry } from './surfaceVisibility';
import { Workspace } from './Workspace';
import { Canvas } from './components/Canvas';
import { SubAgentView } from './components/SubAgentView';
import { MessageBubble } from './components/MessageBubble';
import { mockBackend } from './api/mock';
import { conversationApi } from './api';
import type { AuthUser, Message, OrchTask, TraceItem } from './types';

afterEach(() => { vi.restoreAllMocks(); mockBackend.reset(); });

const noop = vi.fn();
const CUSTOMER: AuthUser = { username: 'khach', role: 'customer' };
const RM: AuthUser = { username: 'rm', role: 'user' };
const ADMIN: AuthUser = { username: 'ql', role: 'admin' };

const taskWithMetrics: OrchTask = {
  id: 't1', conv_id: 'c', role: 'credit', title: 'Thẩm định', status: 'done',
  input_tokens: 18_400, output_tokens: 3_200, cache_read_tokens: 42_000, cache_create_tokens: 1_800,
  duration_ms: 8_240, model: 'glm-4.6', cost: { cost_usd: 0.42 },
};
const trace: TraceItem[] = [{ kind: 'tool', id: '1', task_id: 't1', tool: 'credit_assess' }];

function msgWithMetrics(): Message {
  return {
    id: 'm1', conv_id: 'c', sender: 'assistant', content: 'DSCR = 3.709', ts: '2026-08-25T01:00:00',
    meta: { metrics: { model: 'glm-4.6', duration_ms: 4200, cost_usd: 0.0123, input_tokens: 900, output_tokens: 300 } },
  } as Message;
}

describe('showOpsTelemetry — luật gốc', () => {
  it('customer → false; RM và admin → true (người vận hành cần số này để làm việc)', () => {
    expect(showOpsTelemetry('customer')).toBe(false);
    expect(showOpsTelemetry('user')).toBe(true);
    expect(showOpsTelemetry('admin')).toBe(true);
  });
});

describe('MessageBubble — dòng ⚙model · ⏱ · 💰 · 🔢token', () => {
  it('mặc định (không truyền prop) → VẪN HIỆN — call-site cũ không đổi nghĩa', () => {
    render(<MessageBubble msg={msgWithMetrics()} />);
    expect(screen.getByTestId('main-metrics')).toBeInTheDocument();
  });

  it('showMetrics=false → ẩn dòng metrics, NHƯNG nội dung trả lời còn nguyên', () => {
    render(<MessageBubble msg={msgWithMetrics()} showMetrics={false} />);
    expect(screen.queryByTestId('main-metrics')).not.toBeInTheDocument();
    expect(screen.getByText(/DSCR = 3\.709/)).toBeInTheDocument(); // ẩn số vận hành ≠ nuốt câu trả lời
  });
});

describe('Canvas tab Công việc — khối "Chi phí & token cả ca"', () => {
  const openWork = () => fireEvent.click(screen.getByText(/Công việc/));

  it('mặc định → panel hiện (admin/RM y như trước)', () => {
    render(<Canvas cards={[]} tasks={[taskWithMetrics]} messages={[]} trace={trace} />);
    openWork();
    expect(screen.getByTestId('conv-metrics-panel')).toBeInTheDocument();
  });

  it('showOpsTelemetry=false → panel ẩn (kể cả khi CÓ metrics thật để hiện)', () => {
    render(<Canvas cards={[]} tasks={[taskWithMetrics]} messages={[]} trace={trace} showOpsTelemetry={false} />);
    openWork();
    expect(screen.queryByTestId('conv-metrics-panel')).not.toBeInTheDocument();
    expect(screen.queryByTestId('tool-rank-bar')).not.toBeInTheDocument();
  });
});

describe('SubAgentView — chip metrics + token của sub (khách bấm được vào từ bảng việc)', () => {
  it('mặc định → chip + breakdown hiện', async () => {
    vi.spyOn(conversationApi, 'auditByTask').mockResolvedValue([]);
    render(<SubAgentView task={taskWithMetrics} liveTrace={[]} convId="c" onBack={noop} />);
    await waitFor(() => expect(screen.getByText(/TOKEN CỦA SUB NÀY/)).toBeInTheDocument());
    expect(screen.getByText(/glm-4\.6/)).toBeInTheDocument();
  });

  it('showOpsTelemetry=false → không chip, không breakdown; DIỄN TIẾN vẫn còn', async () => {
    vi.spyOn(conversationApi, 'auditByTask').mockResolvedValue([]);
    render(<SubAgentView task={taskWithMetrics} liveTrace={[]} convId="c" onBack={noop} showOpsTelemetry={false} />);
    await waitFor(() => expect(screen.getByText(/DIỄN TIẾN/)).toBeInTheDocument());
    expect(screen.queryByText(/TOKEN CỦA SUB NÀY/)).not.toBeInTheDocument();
    expect(screen.queryByText(/glm-4\.6/)).not.toBeInTheDocument();
  });
});

describe('Workspace — nối dây thật theo vai (đây mới là thứ khách nhìn thấy)', () => {
  it('RM → nút chọn model HIỆN cạnh ô nhập', async () => {
    render(<Workspace user={RM} onAuthExpired={noop} />);
    fireEvent.click(screen.getByRole('button', { name: /Ca mới/i }));
    await screen.findByLabelText('Ô nhập câu hỏi');
    await waitFor(() => expect(screen.getByTestId('model-select-btn')).toBeInTheDocument());
  });

  it('admin → nút chọn model HIỆN (vai vận hành, giữ nguyên)', async () => {
    render(<Workspace user={ADMIN} onAuthExpired={noop} />);
    fireEvent.click(screen.getByRole('button', { name: /Ca mới/i }));
    await screen.findByLabelText('Ô nhập câu hỏi');
    await waitFor(() => expect(screen.getByTestId('model-select-btn')).toBeInTheDocument());
  });

  it('khách → KHÔNG có nút chọn model, và câu hướng dẫn không bảo "chọn model"', async () => {
    render(<Workspace user={CUSTOMER} onAuthExpired={noop} />);
    fireEvent.click(screen.getByRole('button', { name: /Ca mới/i }));
    await screen.findByLabelText('Ô nhập câu hỏi');
    // đợi 1 nhịp cho getModels() resolve — nếu nút định hiện thì đã kịp hiện
    await waitFor(() => expect(screen.getByText(/Gõ câu hỏi đầu tiên để bắt đầu/)).toBeInTheDocument());
    expect(screen.queryByTestId('model-select-btn')).not.toBeInTheDocument();
    expect(screen.queryByText(/Chọn model/)).not.toBeInTheDocument();
  });

  it('khách VẪN gửi được câu hỏi dù không chọn model (ca tạo với mặc định máy chủ)', async () => {
    const spy = vi.spyOn(conversationApi, 'createConversation');
    render(<Workspace user={CUSTOMER} onAuthExpired={noop} />);
    fireEvent.click(screen.getByRole('button', { name: /Ca mới/i }));
    const input = await screen.findByLabelText('Ô nhập câu hỏi');
    fireEvent.change(input, { target: { value: 'Tôi muốn vay mua nhà' } });
    fireEvent.keyDown(input, { key: 'Enter' });
    // ca ĐƯỢC TẠO, và provider/model = undefined (BE tự chọn) — đây là hệ quả của việc bỏ nút
    await waitFor(() => expect(spy).toHaveBeenCalled());
    expect(spy.mock.calls[0].slice(1)).toEqual([undefined, undefined]);
    await waitFor(() => expect(document.querySelector('.msg-bubble--user')).toHaveTextContent(/vay mua nhà/));
    // đợi lượt đóng hẳn — cùng lý do như 2 test dưới (afterEach reset mock giữa lượt → 404 văng ra ngoài).
    await waitFor(() => expect(screen.getAllByText('Hoàn tất').length).toBeGreaterThan(0), { timeout: 10_000 });
  }, 20_000);

  it('khách chạy trọn 1 lượt → có câu trả lời NHƯNG không dòng metrics nào', async () => {
    render(<Workspace user={CUSTOMER} onAuthExpired={noop} />);
    fireEvent.click(screen.getByRole('button', { name: /Ca mới/i }));
    const input = await screen.findByLabelText('Ô nhập câu hỏi');
    fireEvent.change(input, { target: { value: 'Khách C001 xin vay 5 tỷ — DSCR bao nhiêu?' } });
    fireEvent.keyDown(input, { key: 'Enter' });
    await waitFor(() => expect(screen.getAllByText(/DSCR = 3\.709/).length).toBeGreaterThan(0), { timeout: 10_000 });
    // đợi lượt ĐÓNG hẳn trước khi rời test: afterEach reset mockBackend, nếu turn còn đang stream
    // thì nó tra ca đã bị xoá → 404 văng ra NGOÀI test (unhandled rejection). Lỗi của cách dựng
    // cảnh, không phải của sản phẩm — nhưng để lại thì suite đỏ giả.
    await waitFor(() => expect(screen.getAllByText('Hoàn tất').length).toBeGreaterThan(0), { timeout: 10_000 });
    expect(screen.queryAllByTestId('main-metrics')).toHaveLength(0);
  }, 20_000);

  it('CHỨNG DƯƠNG: cùng lượt đó, RM THẤY dòng metrics → phép đo trên không pass vì lý do sai', async () => {
    render(<Workspace user={RM} onAuthExpired={noop} />);
    fireEvent.click(screen.getByRole('button', { name: /Ca mới/i }));
    const input = await screen.findByLabelText('Ô nhập câu hỏi');
    fireEvent.change(input, { target: { value: 'Khách C001 xin vay 5 tỷ — DSCR bao nhiêu?' } });
    fireEvent.keyDown(input, { key: 'Enter' });
    await waitFor(() => expect(screen.getAllByText(/DSCR = 3\.709/).length).toBeGreaterThan(0), { timeout: 10_000 });
    // đợi lượt ĐÓNG hẳn trước khi rời test: afterEach reset mockBackend, nếu turn còn đang stream
    // thì nó tra ca đã bị xoá → 404 văng ra NGOÀI test (unhandled rejection). Lỗi của cách dựng
    // cảnh, không phải của sản phẩm — nhưng để lại thì suite đỏ giả.
    await waitFor(() => expect(screen.getAllByText('Hoàn tất').length).toBeGreaterThan(0), { timeout: 10_000 });
    await waitFor(() => expect(screen.queryAllByTestId('main-metrics').length).toBeGreaterThan(0), { timeout: 5000 });
  }, 20_000);
});
