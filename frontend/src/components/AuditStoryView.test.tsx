// AuditStoryView.test.tsx — S23 T23-9. Fixture ĐỐI CHIẾU shape thật (curl admin :8888, 24/8, case
// RC-2026-100004/APP08 — xem comment types.ts/AuditStoryView.tsx). Trọng tâm: gaps NỔI BẬT (không
// bị ẩn khi rỗng), steps rỗng, 404, found:false (defensive), ts=null không vỡ format, click-to-copy
// refs, JSON gốc ẩn mặc định (persona thanh tra không phải dev).
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, afterEach, beforeEach } from 'vitest';
import { AuditStoryView } from './AuditStoryView';
import { conversationApi } from '../api';
import { ApiRequestError } from '../api/client';
import type { AuditStory } from '../types';

afterEach(() => vi.restoreAllMocks());

const baseStory: AuditStory = {
  found: true,
  key: 'APP08',
  application_id: 'APP08',
  subject: {
    application_id: 'APP08',
    owner_id: 'C022',
    text: 'Hồ sơ APP08 của khách C022, số tiền 300,000,000 VND, loại vay consumer. Trạng thái hiện tại: disbursed.',
    refs: [{ kind: 'applications', id: 'APP08', ts: '2026-08-24' }],
  },
  steps: [
    { ts: '2026-08-23 22:59:26.609384+00:00', title: 'Ca làm việc', text: "Ca do tài khoản 'admin' mở.", refs: [{ kind: 'conversations', id: 'conv-abc123def456', ts: '2026-08-23 22:59:26.609384+00:00' }] },
    { ts: null, title: 'Căn cứ thẩm định', text: 'Không tìm thấy bản thẩm định nào của khách C022 trong sổ.', refs: [] },
  ],
  gaps: ['Không có bản thẩm định nào của khách C022.'],
};

async function search(key: string) {
  fireEvent.change(screen.getByTestId('audit-story-input'), { target: { value: key } });
  fireEvent.click(screen.getByTestId('audit-story-search'));
}

describe('AuditStoryView — Audit câu chuyện (S23 T23-9)', () => {
  it('idle: chưa tra cứu → hiện hướng dẫn, không gọi API', () => {
    const spy = vi.spyOn(conversationApi, 'getAuditStory');
    render(<AuditStoryView />);
    expect(screen.getByText(/Chưa tra cứu/)).toBeInTheDocument();
    expect(spy).not.toHaveBeenCalled();
  });

  it('render đủ: subject + timeline + gaps — gõ mã rồi bấm Tra cứu', async () => {
    vi.spyOn(conversationApi, 'getAuditStory').mockResolvedValue(baseStory);
    render(<AuditStoryView />);
    await search('APP08');
    await waitFor(() => expect(screen.getByText(/300,000,000 VND/)).toBeInTheDocument());
    expect(screen.getByText('Ca làm việc')).toBeInTheDocument();
    expect(conversationApi.getAuditStory).toHaveBeenCalledWith('APP08');
  });

  it('Enter trong ô input cũng trigger tra cứu (không bắt buộc bấm nút)', async () => {
    vi.spyOn(conversationApi, 'getAuditStory').mockResolvedValue(baseStory);
    render(<AuditStoryView />);
    fireEvent.change(screen.getByTestId('audit-story-input'), { target: { value: 'APP08' } });
    fireEvent.keyDown(screen.getByTestId('audit-story-input'), { key: 'Enter' });
    await waitFor(() => expect(screen.getByText('Ca làm việc')).toBeInTheDocument());
  });

  it('gaps CÓ nội dung → khối cảnh báo NỔI BẬT (role=alert), liệt kê đủ', async () => {
    vi.spyOn(conversationApi, 'getAuditStory').mockResolvedValue(baseStory);
    render(<AuditStoryView />);
    await search('APP08');
    await waitFor(() => expect(screen.getByTestId('audit-story-gaps')).toBeInTheDocument());
    const gapsBlock = screen.getByTestId('audit-story-gaps');
    expect(gapsBlock.getAttribute('role')).toBe('alert');
    expect(screen.getByText(/Không có bản thẩm định nào của khách C022/)).toBeInTheDocument();
  });

  it('gaps:[] → KHÔNG ẩn khối, đổi sang xác nhận tích cực (không phải lỗi hiển thị)', async () => {
    vi.spyOn(conversationApi, 'getAuditStory').mockResolvedValue({ ...baseStory, gaps: [] });
    render(<AuditStoryView />);
    await search('APP08');
    await waitFor(() => expect(screen.getByTestId('audit-story-gaps')).toBeInTheDocument());
    const gapsBlock = screen.getByTestId('audit-story-gaps');
    expect(gapsBlock.getAttribute('role')).toBeNull(); // không phải cảnh báo khi sạch
    expect(screen.getByText(/Không phát hiện khoảng trống nào/)).toBeInTheDocument();
    expect(screen.getByText(/Mọi bước.*đều có bằng chứng/)).toBeInTheDocument();
  });

  it('steps:[] → thông báo rõ, không crash, không render timeline rỗng-im-lặng', async () => {
    vi.spyOn(conversationApi, 'getAuditStory').mockResolvedValue({ ...baseStory, steps: [] });
    render(<AuditStoryView />);
    await search('APP08');
    await waitFor(() => expect(screen.getByTestId('audit-story-steps-empty')).toBeInTheDocument());
    expect(screen.getByText(/Không có bước nào được ghi nhận/)).toBeInTheDocument();
  });

  it('step.ts=null → hiện placeholder rõ ràng, KHÔNG rỗng/"Invalid Date"', async () => {
    vi.spyOn(conversationApi, 'getAuditStory').mockResolvedValue(baseStory);
    render(<AuditStoryView />);
    await search('APP08');
    await waitFor(() => expect(screen.getByText('Căn cứ thẩm định')).toBeInTheDocument());
    expect(screen.getByText('(không có mốc thời gian)')).toBeInTheDocument();
    expect(screen.queryByText(/Invalid Date/)).not.toBeInTheDocument();
  });

  it('404 (không tìm thấy) → thông báo lỗi thân thiện kèm hint, không throw ra ngoài', async () => {
    vi.spyOn(conversationApi, 'getAuditStory').mockRejectedValue(
      new ApiRequestError(404, { code: 'not_found', message: "Không tìm thấy hồ sơ hoặc biên nhận với mã 'XX'.", hint: 'Dùng mã hồ sơ hoặc mã biên nhận.', retryable: false }, 'not_found'),
    );
    render(<AuditStoryView />);
    await search('XX');
    await waitFor(() => expect(screen.getByRole('alert')).toBeInTheDocument());
    expect(screen.getByText(/Không tìm thấy hồ sơ hoặc biên nhận/)).toBeInTheDocument();
    expect(screen.getByText(/Dùng mã hồ sơ hoặc mã biên nhận/)).toBeInTheDocument();
  });

  it('lỗi API không rõ hình dạng (network) → vẫn hiện alert, không văng trắng màn', async () => {
    vi.spyOn(conversationApi, 'getAuditStory').mockRejectedValue(new Error('network'));
    render(<AuditStoryView />);
    await search('APP08');
    await waitFor(() => expect(screen.getByRole('alert')).toBeInTheDocument());
  });

  it('found:false (defensive — BE thật hiện dùng 404, không phải field này) → hiện không-tìm-thấy, không render subject/timeline', async () => {
    vi.spyOn(conversationApi, 'getAuditStory').mockResolvedValue({ ...baseStory, found: false });
    render(<AuditStoryView />);
    await search('APP08');
    await waitFor(() => expect(screen.getByRole('alert')).toBeInTheDocument());
    expect(screen.queryByText('Ca làm việc')).not.toBeInTheDocument();
  });

  it('JSON gốc: ẨN mặc định (persona thanh tra không phải dev) — bấm nút phụ mới hiện', async () => {
    vi.spyOn(conversationApi, 'getAuditStory').mockResolvedValue(baseStory);
    render(<AuditStoryView />);
    await search('APP08');
    await waitFor(() => expect(screen.getByTestId('audit-story-raw-toggle')).toBeInTheDocument());
    expect(screen.queryByTestId('audit-story-raw-json')).not.toBeInTheDocument();
    fireEvent.click(screen.getByTestId('audit-story-raw-toggle'));
    expect(screen.getByTestId('audit-story-raw-json')).toBeInTheDocument();
    expect(screen.getByTestId('audit-story-raw-json').textContent).toContain('"application_id"');
  });

  it('refs: click-to-copy gọi clipboard với đúng "kind:id"', async () => {
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.assign(navigator, { clipboard: { writeText } });
    vi.spyOn(conversationApi, 'getAuditStory').mockResolvedValue(baseStory);
    render(<AuditStoryView />);
    await search('APP08');
    await waitFor(() => expect(screen.getAllByTestId('audit-story-ref').length).toBeGreaterThan(0));
    fireEvent.click(screen.getAllByTestId('audit-story-ref')[0]);
    await waitFor(() => expect(writeText).toHaveBeenCalledWith('applications:APP08'));
  });

  it('step với refs:[] (step 2 của baseStory) không render ref chip nào cho nó — không crash, không render khối rỗng', async () => {
    vi.spyOn(conversationApi, 'getAuditStory').mockResolvedValue(baseStory);
    render(<AuditStoryView />);
    await search('APP08');
    await waitFor(() => expect(screen.getByText('Căn cứ thẩm định')).toBeInTheDocument());
    // step 2 (ts=null) có refs:[] → 0 ref chip cho nó. Tổng ref chip toàn màn = subject(1) + step1(1) = 2.
    expect(screen.getAllByTestId('audit-story-ref').length).toBe(2);
    const step2 = screen.getByTestId('audit-story-step-1');
    expect(step2.querySelectorAll('[data-testid="audit-story-ref"]').length).toBe(0);
  });
});

describe('AuditStoryView — nút Tra cứu bị disable hợp lý', () => {
  beforeEach(() => vi.restoreAllMocks());

  it('input rỗng → nút Tra cứu disabled', () => {
    render(<AuditStoryView />);
    expect(screen.getByTestId('audit-story-search')).toBeDisabled();
  });

  it('gõ khoảng trắng thuần → vẫn disabled (trim())', () => {
    render(<AuditStoryView />);
    fireEvent.change(screen.getByTestId('audit-story-input'), { target: { value: '   ' } });
    expect(screen.getByTestId('audit-story-search')).toBeDisabled();
  });
});
