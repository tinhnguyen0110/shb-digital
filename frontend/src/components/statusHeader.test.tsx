// statusHeader.test.tsx — S28 T28-8: câu trạng thái ở đầu khung chat.
//
// Luật (team-lead chốt P2-4): ô nhập ĐƯỢC PHÉP mở giữa lượt; cái phải sửa là CÂU CHỮ — còn gõ được
// thì header phải nói ra, đừng để người dùng tưởng phải ngồi im. Ngược lại: ô nhập đang KHOÁ thật
// thì tuyệt đối KHÔNG được hứa "vẫn nhắn được" (hứa suông còn tệ hơn im lặng).
//
// Test này đi qua Workspace THẬT (không dựng header giả) vì thứ dễ sai nhất không phải chuỗi, mà là
// điều kiện: câu hứa phải khớp CHÍNH XÁC trạng thái disabled của ô nhập.
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, afterEach } from 'vitest';
import { Workspace } from '../Workspace';
import { mockBackend } from '../api/mock';
import { conversationApi } from '../api';
import type { AuthUser, Conversation, ConversationFullState } from '../types';

afterEach(() => { vi.restoreAllMocks(); mockBackend.reset(); });

const noop = vi.fn();
const RM: AuthUser = { username: 'rm', role: 'user' };

const PROMISE = /vẫn có thể nhắn thêm/;

// Cảnh "sub CÀY NỀN": conversation.status = idle (Main đã trả lời xong lượt) NHƯNG còn task
// chưa-terminal → `teamWorking` bật, `busy` tắt ⇒ ô nhập MỞ. Đây đúng là cửa sổ mà P2-4 nói tới:
// người dùng gõ thêm được và cần được BIẾT là gõ thêm được.
const CONV: Conversation = { id: 'c1', title: 'Ca đang có sub cày nền', status: 'idle', created_at: '2026-08-25T01:00:00' };
const STATE_SUB_RUNNING: ConversationFullState = {
  conversation: CONV,
  messages: [{ id: 'm1', conv_id: 'c1', ts: '2026-08-25T01:00:01', sender: 'assistant', content: 'Dạ em đang cho đội tra hồ sơ ạ.' }],
  tasks: [{ id: 't1', conv_id: 'c1', role: 'credit', title: 'Thẩm định C001', status: 'running' }],
  cards: [],
};

describe('Header trạng thái — lời hứa phải khớp ô nhập (T28-8)', () => {
  it('sub cày nền, ô nhập MỞ → header NÓI RA "vẫn có thể nhắn thêm"', async () => {
    vi.spyOn(conversationApi, 'listConversations').mockResolvedValue([CONV]);
    vi.spyOn(conversationApi, 'getConversation').mockResolvedValue(STATE_SUB_RUNNING);
    render(<Workspace user={RM} onAuthExpired={noop} />);

    await waitFor(() => expect(screen.getByText(PROMISE)).toBeInTheDocument());
    // chứng dương cho chính lời hứa: ô nhập PHẢI đang mở thật, không chỉ là chữ
    expect((screen.getByLabelText('Ô nhập câu hỏi') as HTMLTextAreaElement).disabled).toBe(false);
  });


  it('đang chạy (ô nhập KHOÁ) → chỉ "Đội đang xử lý…", KHÔNG hứa nhắn thêm', async () => {
    render(<Workspace user={RM} onAuthExpired={noop} />);
    fireEvent.click(screen.getByRole('button', { name: /Ca mới/i }));
    const input = await screen.findByLabelText('Ô nhập câu hỏi');
    fireEvent.change(input, { target: { value: 'Khách C001 xin vay 5 tỷ — DSCR bao nhiêu?' } });
    fireEvent.keyDown(input, { key: 'Enter' });

    // lúc lượt đang chạy: header báo đang xử lý VÀ ô nhập disabled → không được hứa gì
    await waitFor(() => expect(screen.getByText(/Đội đang xử lý…/)).toBeInTheDocument(), { timeout: 5000 });
    const openNow = !(screen.getByLabelText('Ô nhập câu hỏi') as HTMLTextAreaElement).disabled;
    const promised = screen.queryByText(PROMISE) !== null;
    // BẤT BIẾN: hứa ⇒ ô nhập phải đang mở. (Viết dạng kéo theo để không phụ thuộc timing của mock:
    // dù bắt được lúc chạy hay lúc sub cày nền, luật vẫn phải đúng.)
    expect(promised && !openNow).toBe(false);

    await waitFor(() => expect(screen.getAllByText('Hoàn tất').length).toBeGreaterThan(0), { timeout: 10_000 });
  }, 20_000);

  it('lượt xong → header về trạng thái ca, không còn câu "đang xử lý"', async () => {
    render(<Workspace user={RM} onAuthExpired={noop} />);
    fireEvent.click(screen.getByRole('button', { name: /Ca mới/i }));
    const input = await screen.findByLabelText('Ô nhập câu hỏi');
    fireEvent.change(input, { target: { value: 'Khách C001 xin vay 5 tỷ — DSCR bao nhiêu?' } });
    fireEvent.keyDown(input, { key: 'Enter' });
    await waitFor(() => expect(screen.getAllByText('Hoàn tất').length).toBeGreaterThan(0), { timeout: 10_000 });
    expect(screen.queryByText(/Đội đang xử lý…/)).not.toBeInTheDocument();
    expect(screen.queryByText(PROMISE)).not.toBeInTheDocument();
  }, 20_000);
});
