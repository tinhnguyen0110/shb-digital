// Login.otp.test.tsx — S19 T19-3 (chốt cuối, update #2): Login = ĐÚNG 2 CỬA — OTP email (MẶC
// ĐỊNH, cửa DUY NHẤT còn form) + Google. Không còn form user/pass (kể cả bản thu gọn "Đăng nhập
// nội bộ" — đã huỷ, test cũ archive ở Login.staff.test.tsx.bak), không còn form đăng ký. 2 bước
// (email → mã 6 số), lỗi verify collapse về ĐÚNG MỘT câu chung (T19-1 chống oracle), lỗi khác
// (rate-limit/kênh gửi) hiện nguyên message+hint từ server, code KHÔNG bị cast số ("000000" giữ nguyên).
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, afterEach } from 'vitest';
import { Login } from './Login';
import { conversationApi } from '../api';
import { ApiRequestError } from '../api/client';

afterEach(() => vi.restoreAllMocks());

describe('Login — cửa OTP (S19 T19-3, mặt tiền mặc định)', () => {
  it('mở Login → OTP là cửa MẶC ĐỊNH, hiện field Email, KHÔNG có Tên đăng nhập/Mật khẩu', () => {
    render(<Login onSuccess={vi.fn()} />);
    expect(screen.getByLabelText('Email nhận mã')).toBeInTheDocument();
    expect(screen.queryByLabelText('Tên đăng nhập')).not.toBeInTheDocument();
    expect(screen.queryByLabelText('Mật khẩu')).not.toBeInTheDocument();
  });

  // Update #2 (architect, chốt cuối): KHÔNG BẤT KỲ form user/pass nào (kể cả cửa staff thu gọn đã
  // huỷ) và KHÔNG form đăng ký — 1 assert quý dời từ Login.staff.test.tsx (archived) sang đây,
  // gộp cùng "no user/pass" để soát TRỌN DOM một lần cho trạng thái Login CUỐI CÙNG.
  it('DOM Login CUỐI: KHÔNG chữ "Đăng ký", KHÔNG field user/pass nào — chỉ còn OTP+Google', () => {
    const { container } = render(<Login onSuccess={vi.fn()} />);
    expect(container.textContent).not.toMatch(/Đăng ký/);
    expect(container.querySelector('input[name="username"]')).toBeNull();
    expect(container.querySelector('input[name="password"]')).toBeNull();
    expect(container.querySelector('input[name="email"]')).toBeNull(); // field email đăng ký cũ
  });

  it('email SAI định dạng → báo lỗi tại chỗ, KHÔNG gọi otpRequest', () => {
    const spy = vi.spyOn(conversationApi, 'otpRequest');
    render(<Login onSuccess={vi.fn()} />);
    fireEvent.change(screen.getByLabelText('Email nhận mã'), { target: { value: 'khong-phai-email' } });
    fireEvent.click(screen.getByRole('button', { name: /Gửi mã/ }));
    expect(screen.getByRole('alert')).toHaveTextContent(/Nhập email hợp lệ/);
    expect(spy).not.toHaveBeenCalled();
  });

  it('email hợp lệ → gọi otpRequest, thành công → chuyển sang bước nhập mã + hiện email đã gửi', async () => {
    const spy = vi.spyOn(conversationApi, 'otpRequest').mockResolvedValue({ ok: true });
    render(<Login onSuccess={vi.fn()} />);
    fireEvent.change(screen.getByLabelText('Email nhận mã'), { target: { value: 'tester@example.test' } });
    fireEvent.click(screen.getByRole('button', { name: /Gửi mã/ }));
    await waitFor(() => expect(spy).toHaveBeenCalledWith('tester@example.test'));
    await waitFor(() => expect(screen.getByLabelText('Mã 6 số')).toBeInTheDocument());
    expect(screen.getByText(/Đã gửi mã tới/)).toHaveTextContent('tester@example.test');
  });

  it('bước request lỗi otp_rate_limited → hiện NGUYÊN message+hint từ server (không tự chế)', async () => {
    vi.spyOn(conversationApi, 'otpRequest').mockRejectedValue(
      new ApiRequestError(429, { code: 'otp_rate_limited', message: 'Yêu cầu quá nhiều lần.', hint: 'Thử lại sau ít phút.', retryable: true }, 'x'),
    );
    render(<Login onSuccess={vi.fn()} />);
    fireEvent.change(screen.getByLabelText('Email nhận mã'), { target: { value: 'a@b.com' } });
    fireEvent.click(screen.getByRole('button', { name: /Gửi mã/ }));
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent(/Yêu cầu quá nhiều lần.*Thử lại sau ít phút/));
  });

  it('bước request lỗi otp_channel_unavailable → hiện hint trỏ Google/account demo NGUYÊN VĂN', async () => {
    vi.spyOn(conversationApi, 'otpRequest').mockRejectedValue(
      new ApiRequestError(503, { code: 'otp_channel_unavailable', message: 'Kênh gửi mã chưa cấu hình.', hint: 'Dùng Google hoặc account demo.', retryable: false }, 'x'),
    );
    render(<Login onSuccess={vi.fn()} />);
    fireEvent.change(screen.getByLabelText('Email nhận mã'), { target: { value: 'random@gmail.com' } });
    fireEvent.click(screen.getByRole('button', { name: /Gửi mã/ }));
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent(/Dùng Google hoặc account demo/));
  });

  async function toCodeStep(email = 'tester@example.test') {
    vi.spyOn(conversationApi, 'otpRequest').mockResolvedValue({ ok: true });
    render(<Login onSuccess={vi.fn()} />);
    fireEvent.change(screen.getByLabelText('Email nhận mã'), { target: { value: email } });
    fireEvent.click(screen.getByRole('button', { name: /Gửi mã/ }));
    await waitFor(() => expect(screen.getByLabelText('Mã 6 số')).toBeInTheDocument());
  }

  it('mã 6 số ĐÚNG → otpVerify(email, code) đúng tham số → onSuccess(user)', async () => {
    vi.spyOn(conversationApi, 'otpRequest').mockResolvedValue({ ok: true });
    const verifySpy = vi.spyOn(conversationApi, 'otpVerify').mockResolvedValue({
      token: 't', user: { username: 'tester@example.test', role: 'customer', owner_id: null },
    });
    const onSuccess = vi.fn();
    render(<Login onSuccess={onSuccess} />);
    fireEvent.change(screen.getByLabelText('Email nhận mã'), { target: { value: 'tester@example.test' } });
    fireEvent.click(screen.getByRole('button', { name: /Gửi mã/ }));
    await waitFor(() => expect(screen.getByLabelText('Mã 6 số')).toBeInTheDocument());
    fireEvent.change(screen.getByLabelText('Mã 6 số'), { target: { value: '111111' } });
    fireEvent.click(screen.getByRole('button', { name: /Xác nhận & vào/ }));
    await waitFor(() => expect(verifySpy).toHaveBeenCalledWith('tester@example.test', '111111'));
    await waitFor(() => expect(onSuccess).toHaveBeenCalledWith({ username: 'tester@example.test', role: 'customer', owner_id: null }));
  });

  it('mã "000000" (zero-pad) → truyền ĐÚNG chuỗi "000000", KHÔNG bị cast số', async () => {
    await toCodeStep();
    const verifySpy = vi.spyOn(conversationApi, 'otpVerify').mockResolvedValue({
      token: 't', user: { username: 'tester@example.test', role: 'customer', owner_id: null },
    });
    fireEvent.change(screen.getByLabelText('Mã 6 số'), { target: { value: '000000' } });
    fireEvent.click(screen.getByRole('button', { name: /Xác nhận & vào/ }));
    await waitFor(() => expect(verifySpy).toHaveBeenCalledWith('tester@example.test', '000000'));
  });

  it('verify FAIL (otp_invalid) → hiện ĐÚNG MỘT câu chung, KHÔNG lộ message thật của server (chống oracle)', async () => {
    await toCodeStep();
    // server (giả định) lỡ gửi message khác nhau tuỳ lý do — FE PHẢI KHÔNG dùng message đó cho code này.
    vi.spyOn(conversationApi, 'otpVerify').mockRejectedValue(
      new ApiRequestError(401, { code: 'otp_invalid', message: 'Đã hết attempt (5/5) — email này bị khoá tạm.', hint: 'x', retryable: false }, 'x'),
    );
    fireEvent.change(screen.getByLabelText('Mã 6 số'), { target: { value: '999999' } });
    fireEvent.click(screen.getByRole('button', { name: /Xác nhận & vào/ }));
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('Mã không đúng hoặc đã hết hạn.'));
    // KHÔNG được lộ chi tiết "5/5"/"khoá tạm" — đó chính là oracle T19-1 vừa bịt ở BE.
    expect(screen.queryByText(/5\/5|khoá tạm/)).not.toBeInTheDocument();
  });

  it('nút "← Đổi email" → quay lại bước email, xoá lỗi cũ', async () => {
    await toCodeStep();
    vi.spyOn(conversationApi, 'otpVerify').mockRejectedValue(
      new ApiRequestError(401, { code: 'otp_invalid', message: 'x', hint: 'x', retryable: false }, 'x'),
    );
    fireEvent.change(screen.getByLabelText('Mã 6 số'), { target: { value: '000000' } });
    fireEvent.click(screen.getByRole('button', { name: /Xác nhận & vào/ }));
    await waitFor(() => expect(screen.getByRole('alert')).toBeInTheDocument());
    fireEvent.click(screen.getByRole('button', { name: /Đổi email/ }));
    expect(screen.getByLabelText('Email nhận mã')).toBeInTheDocument();
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
  });

  it('nút "Gửi lại mã" → gọi otpRequest lại với CÙNG email', async () => {
    const spy = vi.spyOn(conversationApi, 'otpRequest').mockResolvedValue({ ok: true });
    render(<Login onSuccess={vi.fn()} />);
    fireEvent.change(screen.getByLabelText('Email nhận mã'), { target: { value: 'tester@example.test' } });
    fireEvent.click(screen.getByRole('button', { name: /Gửi mã/ }));
    await waitFor(() => expect(screen.getByLabelText('Mã 6 số')).toBeInTheDocument());
    expect(spy).toHaveBeenCalledTimes(1);
    fireEvent.click(screen.getByRole('button', { name: /Gửi lại mã/ }));
    await waitFor(() => expect(spy).toHaveBeenCalledTimes(2));
    expect(spy).toHaveBeenLastCalledWith('tester@example.test');
  });

  it('mã rỗng → báo lỗi tại chỗ, KHÔNG gọi otpVerify', async () => {
    await toCodeStep();
    const spy = vi.spyOn(conversationApi, 'otpVerify');
    fireEvent.click(screen.getByRole('button', { name: /Xác nhận & vào/ }));
    expect(screen.getByRole('alert')).toHaveTextContent(/Nhập mã 6 số/);
    expect(spy).not.toHaveBeenCalled();
  });

  it('khối Google hiện ở bước email, ẨN ở bước nhập mã (giữa chừng xác thực không phải lối thoát hợp lý)', async () => {
    vi.spyOn(conversationApi, 'otpRequest').mockResolvedValue({ ok: true });
    render(<Login onSuccess={vi.fn()} googleEnabled={true} />);
    expect(screen.getByTestId('login-google')).toBeInTheDocument(); // bước email vẫn hiện Google
    fireEvent.change(screen.getByLabelText('Email nhận mã'), { target: { value: 'tester@example.test' } });
    fireEvent.click(screen.getByRole('button', { name: /Gửi mã/ }));
    await waitFor(() => expect(screen.getByLabelText('Mã 6 số')).toBeInTheDocument());
    expect(screen.queryByTestId('login-google')).not.toBeInTheDocument();
  });
});
