// embed.test.tsx — S24 T24-4. Khoá phần LOGIC của mount/config (dispatch: "vitest cho phần logic
// mount/config"). Trọng tâm: mọi tham số nhận vào phải DÙNG THẬT hoặc BÁO LỖI — cấm nhận rồi
// lặng lẽ bỏ qua (D-128). Không test look-and-feel (đó là việc của vòng Chrome).

import { describe, it, expect, afterEach, beforeEach, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { mount } from './index';
import { EmbedChat } from './EmbedChat';
import { apiUrl, authHeaders, getRuntimeConfig, isCrossOrigin, resetRuntimeConfig, setRuntimeConfig } from '../api/runtimeConfig';
import { conversationApi } from '../api';

beforeEach(() => resetRuntimeConfig());
afterEach(() => { resetRuntimeConfig(); vi.restoreAllMocks(); document.body.innerHTML = ''; });

describe('runtimeConfig — mặc định KHÔNG đổi hành vi app thường', () => {
  it('chưa set gì → apiUrl trả nguyên path tương đối, authHeaders rỗng', () => {
    expect(apiUrl('/api/me')).toBe('/api/me');
    expect(authHeaders()).toEqual({});
    expect(isCrossOrigin()).toBe(false);
  });

  it('set apiBase → ghép vào path; bỏ "/" thừa ở cuối, không sinh "//"', () => {
    setRuntimeConfig({ apiBase: 'https://bank.example.com/' });
    expect(apiUrl('/api/me')).toBe('https://bank.example.com/api/me');
  });

  it('set token → sinh header Bearer (đây là thứ làm `token` chạy THẬT, không phải tham số trang trí)', () => {
    setRuntimeConfig({ token: 'jwt123' });
    expect(authHeaders()).toEqual({ Authorization: 'Bearer jwt123' });
  });

  it('token rỗng/undefined → KHÔNG gắn header (đừng gửi "Bearer " cụt)', () => {
    setRuntimeConfig({ token: '' });
    expect(authHeaders()).toEqual({});
  });

  it('reset → về đúng mặc định', () => {
    setRuntimeConfig({ apiBase: 'https://x.test', token: 'a' });
    resetRuntimeConfig();
    expect(getRuntimeConfig()).toEqual({ apiBase: '', token: null });
  });

  it('apiBase cùng origin → KHÔNG coi là cross-origin (không báo động giả)', () => {
    setRuntimeConfig({ apiBase: window.location.origin });
    expect(isCrossOrigin()).toBe(false);
  });

  it('apiBase khác origin → nhận diện được (để widget báo lỗi CORS thay vì chết câm)', () => {
    setRuntimeConfig({ apiBase: 'https://khac-origin.example.com' });
    expect(isCrossOrigin()).toBe(true);
  });

  it('apiBase rác không parse được → false, để lỗi thật nổi ở tầng fetch chứ không đoán thay', () => {
    setRuntimeConfig({ apiBase: ':::không-phải-url' });
    expect(isCrossOrigin()).toBe(false);
  });
});

describe('mount() — hợp đồng công khai', () => {
  it('el là selector không tồn tại → NÉM lỗi kèm selector, KHÔNG im lặng bỏ qua', () => {
    expect(() => mount({ el: '#khong-co-that' })).toThrowError(/#khong-co-that/);
  });

  it('thiếu el → ném lỗi nói rõ cần gì', () => {
    // @ts-expect-error — cố tình gọi sai để khoá hành vi defensive
    expect(() => mount({})).toThrowError(/mount\(\)/);
  });

  it('mount thành công → render vào ĐÚNG node host + set runtimeConfig từ tham số', async () => {
    vi.spyOn(conversationApi, 'me').mockRejectedValue(new Error('chưa đăng nhập'));
    const host = document.createElement('div');
    host.id = 'diem-gan';
    document.body.appendChild(host);

    const handle = mount({ el: '#diem-gan', apiBase: '', token: 'jwt-abc', title: 'Trợ lý test' });
    await waitFor(() => expect(host.querySelector('.shb-embed')).toBeTruthy());

    expect(getRuntimeConfig()).toEqual({ apiBase: '', token: 'jwt-abc' });
    expect(host.textContent).toContain('Trợ lý test');
    handle.unmount();
  });

  it('unmount → gỡ DOM và XOÁ cấu hình runtime (không để token rò sang lần mount sau)', async () => {
    vi.spyOn(conversationApi, 'me').mockRejectedValue(new Error('chưa đăng nhập'));
    const host = document.createElement('div');
    document.body.appendChild(host);

    const handle = mount({ el: host, token: 'jwt-xyz' });
    await waitFor(() => expect(host.querySelector('.shb-embed')).toBeTruthy());
    handle.unmount();

    await waitFor(() => expect(host.querySelector('.shb-embed')).toBeNull());
    expect(getRuntimeConfig()).toEqual({ apiBase: '', token: null });
  });

  it('nhận thẳng HTMLElement (không chỉ selector)', async () => {
    vi.spyOn(conversationApi, 'me').mockRejectedValue(new Error('x'));
    const host = document.createElement('div');
    document.body.appendChild(host);
    const handle = mount({ el: host });
    await waitFor(() => expect(host.querySelector('.shb-embed')).toBeTruthy());
    handle.unmount();
  });
});

describe('EmbedChat — nhánh trạng thái', () => {
  it('cross-origin → báo lỗi CORS RÕ RÀNG và KHÔNG gọi API (đỡ để người nhúng ngồi đoán)', async () => {
    const meSpy = vi.spyOn(conversationApi, 'me');
    setRuntimeConfig({ apiBase: 'https://origin-khac.example.com' });
    render(<EmbedChat hasToken={false} />);
    await waitFor(() => expect(screen.getByTestId('embed-crossorigin')).toBeInTheDocument());
    expect(screen.getByText(/Backend chưa bật CORS/)).toBeInTheDocument();
    expect(meSpy).not.toHaveBeenCalled();
  });

  it('chưa đăng nhập + không có token → hiện form OTP (dùng luồng sẵn có, không cửa auth mới)', async () => {
    vi.spyOn(conversationApi, 'me').mockRejectedValue(new Error('401'));
    render(<EmbedChat hasToken={false} />);
    await waitFor(() => expect(screen.getByTestId('embed-login')).toBeInTheDocument());
    expect(screen.getByTestId('embed-email')).toBeInTheDocument();
  });

  it('host đã cấp token → KHÔNG hỏi đăng nhập, vào thẳng khung chat', async () => {
    vi.spyOn(conversationApi, 'me').mockRejectedValue(new Error('401'));
    render(<EmbedChat hasToken />);
    await waitFor(() => expect(screen.getByTestId('embed-messages')).toBeInTheDocument());
    expect(screen.queryByTestId('embed-login')).not.toBeInTheDocument();
  });

  it('đã có phiên cookie → vào thẳng chat, hiện tên người dùng', async () => {
    vi.spyOn(conversationApi, 'me').mockResolvedValue({ user: { username: 'khach@demo.test', role: 'customer', owner_id: 'C1' } });
    render(<EmbedChat hasToken={false} />);
    await waitFor(() => expect(screen.getByTestId('embed-messages')).toBeInTheDocument());
    expect(screen.getByText('khach@demo.test')).toBeInTheDocument();
  });

  // Regression cho bug bắt được lúc verify Chrome 24/8: stream xong thì chữ BIẾN MẤT (turnDone chỉ
  // tắt bubble mà không ghim message). Test cũ không thấy vì không chạy trọn vòng stream→done —
  // nên test này bơm SSE thật qua transport giả, đi đúng đường useConversationSSE.
  it('stream xong (turn.done) → câu trả lời PHẢI còn trên khung chat, không biến mất', async () => {
    vi.spyOn(conversationApi, 'me').mockResolvedValue({ user: { username: 'k@d.test', role: 'customer', owner_id: 'C1' } });
    // Full state PHẢI chứa câu hỏi vừa gửi — server thật persist message rồi trả về ở refetch
    // (SSE onopen). Nếu fixture trả messages:[] thì nó mô phỏng một server KHÔNG lưu gì, và
    // applyFullState sẽ xoá luôn message lạc quan phía client — đó là kịch bản giả, không phải
    // hành vi thật, nên đừng khoá test theo nó.
    vi.spyOn(conversationApi, 'getConversation').mockResolvedValue({
      conversation: { id: 'c1', title: 'Ca', status: 'idle' },
      messages: [{ id: 'm1', conv_id: 'c1', ts: '2026-08-24T00:00:00Z', sender: 'user', content: 'Vay mua nhà cần gì?' }],
      tasks: [],
    } as never);

    let emit: ((data: string) => void) | null = null;
    vi.spyOn(conversationApi, 'openEventSource').mockImplementation(() => {
      const es = { onopen: null, onmessage: null, onerror: null, close: () => {} } as {
        onopen: (() => void) | null; onmessage: ((m: { data: string }) => void) | null;
        onerror: (() => void) | null; close: () => void;
      };
      queueMicrotask(() => { es.onopen?.(); emit = (data) => es.onmessage?.({ data }); });
      return es;
    });
    vi.spyOn(conversationApi, 'createConversation').mockResolvedValue({ id: 'c1', title: 'Ca', status: 'idle' } as never);
    vi.spyOn(conversationApi, 'sendChat').mockResolvedValue(undefined);

    const { fireEvent } = await import('@testing-library/react');
    render(<EmbedChat hasToken />);
    await waitFor(() => expect(screen.getByTestId('embed-messages')).toBeInTheDocument());

    fireEvent.change(screen.getByPlaceholderText('Nhập câu hỏi…'), { target: { value: 'Vay mua nhà cần gì?' } });
    fireEvent.keyDown(screen.getByPlaceholderText('Nhập câu hỏi…'), { key: 'Enter' });
    await waitFor(() => expect(emit).toBeTruthy());

    const frame = (seq: number, body: Record<string, unknown>) =>
      JSON.stringify({ type: 'chat.delta', conversation_id: 'c1', seq, ts: '2026-08-24T00:00:00Z', data: { turn_id: 't1', ...body } });
    emit!(frame(1, { chunk: 'Cần sổ đỏ' }));
    await waitFor(() => expect(screen.getByText(/Cần sổ đỏ/)).toBeInTheDocument());

    emit!(frame(2, { chunk: ' và hợp đồng.', done: true, full_text: 'Cần sổ đỏ và hợp đồng.' }));

    // điểm chốt: SAU khi done, chữ vẫn phải còn (trước fix thì biến mất sạch)
    await waitFor(() => expect(screen.getByText('Cần sổ đỏ và hợp đồng.')).toBeInTheDocument());
    expect(screen.getByText('Vay mua nhà cần gì?')).toBeInTheDocument();
  });

  it('conversation.status=failed → hiện lỗi NHÌN THẤY ĐƯỢC, không im lặng như không có gì', async () => {
    vi.spyOn(conversationApi, 'me').mockResolvedValue({ user: { username: 'k@d.test', role: 'customer', owner_id: 'C1' } });
    vi.spyOn(conversationApi, 'getConversation').mockResolvedValue({
      conversation: { id: 'c1', title: 'Ca', status: 'idle' }, messages: [], tasks: [],
    } as never);
    vi.spyOn(conversationApi, 'createConversation').mockResolvedValue({ id: 'c1', title: 'Ca', status: 'idle' } as never);
    vi.spyOn(conversationApi, 'sendChat').mockResolvedValue(undefined);

    let emit: ((data: string) => void) | null = null;
    vi.spyOn(conversationApi, 'openEventSource').mockImplementation(() => {
      const es = { onopen: null, onmessage: null, onerror: null, close: () => {} } as {
        onopen: (() => void) | null; onmessage: ((m: { data: string }) => void) | null;
        onerror: (() => void) | null; close: () => void;
      };
      queueMicrotask(() => { es.onopen?.(); emit = (data) => es.onmessage?.({ data }); });
      return es;
    });

    const { fireEvent } = await import('@testing-library/react');
    render(<EmbedChat hasToken />);
    await waitFor(() => expect(screen.getByTestId('embed-messages')).toBeInTheDocument());
    fireEvent.change(screen.getByPlaceholderText('Nhập câu hỏi…'), { target: { value: 'x' } });
    fireEvent.keyDown(screen.getByPlaceholderText('Nhập câu hỏi…'), { key: 'Enter' });
    await waitFor(() => expect(emit).toBeTruthy());

    emit!(JSON.stringify({ type: 'conversation.status', conversation_id: 'c1', seq: null, ts: 't', data: { status: 'failed' } }));
    await waitFor(() => expect(screen.getByRole('alert')).toBeInTheDocument());
    expect(screen.getByText(/Lượt xử lý gặp lỗi/)).toBeInTheDocument();
  });

  it('OTP: gửi mã → chuyển bước nhập mã (gọi đúng endpoint sẵn có)', async () => {
    vi.spyOn(conversationApi, 'me').mockRejectedValue(new Error('401'));
    const req = vi.spyOn(conversationApi, 'otpRequest').mockResolvedValue({ ok: true });
    render(<EmbedChat hasToken={false} />);
    await waitFor(() => expect(screen.getByTestId('embed-email')).toBeInTheDocument());

    const { fireEvent } = await import('@testing-library/react');
    fireEvent.change(screen.getByTestId('embed-email'), { target: { value: 'a@b.test' } });
    fireEvent.click(screen.getByTestId('embed-send-code'));

    await waitFor(() => expect(screen.getByTestId('embed-code')).toBeInTheDocument());
    expect(req).toHaveBeenCalledWith('a@b.test');
  });
});
