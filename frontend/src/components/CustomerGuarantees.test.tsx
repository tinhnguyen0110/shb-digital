// CustomerGuarantees.test.tsx — S28 T28-11 (viết lại từ bản T28-6).
//
// Đổi hình dạng: khối 6 câu ở đầu cột chat → DÒNG NHỎ dưới ô nhập + hộp mở ra xem đủ.
// Logic giữ nguyên (endpoint khách · nhánh lỗi · fail-closed theo `wording_status`), nên bộ test
// giữ nguyên mấy điều phải-đúng cũ và THÊM hai điều mới mà hình dạng này đẻ ra:
//   1. Dòng nhỏ KHÔNG được phụ thuộc API — 403/hỏng/`draft` thì dòng vẫn đứng (nếu không, sự cố
//      kỹ thuật biến thành "ngân hàng chẳng hứa gì").
//   2. Chưa bấm thì KHÔNG gọi API (dòng nhỏ không cần dữ liệu; nạp sẵn cho mọi khách là phí).
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi, afterEach } from 'vitest';
import { CustomerGuaranteesBar } from './CustomerGuarantees';
import { conversationApi } from '../api';
import type { CustomerGuaranteesResponse } from '../types';

afterEach(() => vi.restoreAllMocks());

const CLAIM_1 = 'Trợ lý không bao giờ tự chuyển tiền vượt quyền: khoản trong hạn mức 500 triệu được duyệt ngay theo phân cấp ngân hàng quy định; từ 500 triệu trở lên luôn có nhân viên ngân hàng xem xét và phê duyệt.';
const CLAIM_2 = 'Trợ lý chỉ xem được hồ sơ của chính quý khách — không đọc được thông tin của khách hàng khác.';

const res: CustomerGuaranteesResponse = {
  generated_at: '2026-08-25T01:00:00Z',
  wording_status: 'approved',
  guarantees: [{ claim_vi: CLAIM_1 }, { claim_vi: CLAIM_2 }],
};

const openBox = () => fireEvent.click(screen.getByTestId('cg-bar-open'));

describe('Dòng cam kết (T28-11) — dòng nhỏ dưới ô nhập', () => {
  it('LUÔN hiện dòng nhỏ, và CHƯA bấm thì KHÔNG gọi API', () => {
    const spy = vi.spyOn(conversationApi, 'getCustomerGuarantees');
    render(<CustomerGuaranteesBar />);
    expect(screen.getByText(/Trợ lý làm việc trong giới hạn ngân hàng cho phép/)).toBeInTheDocument();
    expect(screen.getByTestId('cg-bar-open')).toBeInTheDocument();
    expect(spy).not.toHaveBeenCalled();
  });

  it('đường-hiện-mặc-định KHÔNG có role="alert" (T28-11 ý 6) và không có hộp', () => {
    render(<CustomerGuaranteesBar />);
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
    expect(screen.queryByTestId('cg-modal')).not.toBeInTheDocument();
  });

  it('bấm → gọi ĐÚNG endpoint KHÁCH (không phải bản admin) và hiện đủ câu + tiêu đề đã duyệt', async () => {
    const cust = vi.spyOn(conversationApi, 'getCustomerGuarantees').mockResolvedValue(res);
    const admin = vi.spyOn(conversationApi, 'getAgentSurface');
    render(<CustomerGuaranteesBar />);
    openBox();
    await waitFor(() => expect(screen.getByText('Cam kết an toàn của trợ lý')).toBeInTheDocument());
    expect(cust).toHaveBeenCalled();
    expect(admin).not.toHaveBeenCalled();
    expect(await screen.findByText(new RegExp('không bao giờ tự chuyển tiền vượt quyền'))).toBeInTheDocument();
    expect(screen.getByText(new RegExp('chỉ xem được hồ sơ của chính quý khách'))).toBeInTheDocument();
  });

  it('KHÔNG còn chuỗi [[WORDING-PENDING]] ở BẤT KỲ nhánh nào', async () => {
    vi.spyOn(conversationApi, 'getCustomerGuarantees').mockResolvedValue(res);
    const { container } = render(<CustomerGuaranteesBar />);
    expect(container.textContent).not.toMatch(/WORDING-PENDING/); // trước khi mở
    openBox();
    await waitFor(() => expect(screen.getByTestId('cg-modal')).toBeInTheDocument());
    expect(container.textContent).not.toMatch(/WORDING-PENDING/); // sau khi mở
  });
});

describe('Nhánh lỗi — dòng nhỏ phải SỐNG SÓT qua lỗi API (T28-11 ý 4)', () => {
  it('API hỏng → dòng nhỏ VẪN hiện; câu lỗi chỉ nằm TRONG hộp, có role="alert"', async () => {
    vi.spyOn(conversationApi, 'getCustomerGuarantees').mockRejectedValue(new Error('network'));
    render(<CustomerGuaranteesBar />);
    // dòng nhỏ có mặt TRƯỚC khi mở…
    expect(screen.getByText(/Trợ lý làm việc trong giới hạn ngân hàng cho phép/)).toBeInTheDocument();
    openBox();
    await waitFor(() => expect(screen.getByRole('alert')).toBeInTheDocument());
    expect(screen.getByText(/Chưa tải được nội dung cam kết/)).toBeInTheDocument();
    // câu này được phép khẳng định vì phanh nằm server-side, không phụ thuộc màn hình
    expect(screen.getByText(/vẫn được hệ thống thi hành bình thường/)).toBeInTheDocument();
    // …VÀ VẪN có mặt SAU khi lỗi đã xảy ra — đây mới là điều T28-11 ý 4 đòi
    expect(screen.getByText(/Trợ lý làm việc trong giới hạn ngân hàng cho phép/)).toBeInTheDocument();
  });

  it('danh sách RỖNG → đi cùng lối với lỗi (chưa có câu riêng cho ca này)', async () => {
    vi.spyOn(conversationApi, 'getCustomerGuarantees').mockResolvedValue({ ...res, guarantees: [] });
    render(<CustomerGuaranteesBar />);
    openBox();
    await waitFor(() => expect(screen.getByRole('alert')).toBeInTheDocument());
    expect(screen.getByText('Cam kết an toàn của trợ lý')).toBeInTheDocument();
  });
});

describe('Fail-closed theo wording_status (amendment T28-6, D-129)', () => {
  it('wording_status="draft" → KHÔNG câu nào lọt ra, rơi nhánh lỗi', async () => {
    vi.spyOn(conversationApi, 'getCustomerGuarantees').mockResolvedValue({ ...res, wording_status: 'draft' });
    const { container } = render(<CustomerGuaranteesBar />);
    openBox();
    await waitFor(() => expect(screen.getByRole('alert')).toBeInTheDocument());
    expect(container.textContent).not.toMatch(/không bao giờ tự chuyển tiền vượt quyền/);
    expect(container.textContent).not.toMatch(/chỉ xem được hồ sơ của chính quý khách/);
  });

  it('wording_status LẠ/THIẾU cũng ĐÓNG — mặc định an toàn, không chỉ chặn mỗi "draft"', async () => {
    for (const bad of ['', 'APPROVED', 'pending_review', undefined as unknown as string]) {
      vi.spyOn(conversationApi, 'getCustomerGuarantees').mockResolvedValue({ ...res, wording_status: bad });
      const { container, unmount } = render(<CustomerGuaranteesBar />);
      openBox();
      await waitFor(() => expect(screen.getByRole('alert')).toBeInTheDocument());
      expect(container.textContent).not.toMatch(/không bao giờ tự chuyển tiền vượt quyền/);
      unmount();
    }
  });

  it('CHỨNG DƯƠNG: cùng dữ liệu với "approved" thì HIỆN đủ — cửa không kẹt cứng', async () => {
    vi.spyOn(conversationApi, 'getCustomerGuarantees').mockResolvedValue(res);
    render(<CustomerGuaranteesBar />);
    openBox();
    await waitFor(() => expect(screen.getByText(new RegExp('không bao giờ tự chuyển tiền vượt quyền'))).toBeInTheDocument());
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
  });
});

describe('Đóng hộp + không lộ chi tiết nội bộ', () => {
  it('Esc đóng hộp; nút ✕ đóng hộp; dòng nhỏ còn nguyên sau khi đóng', async () => {
    vi.spyOn(conversationApi, 'getCustomerGuarantees').mockResolvedValue(res);
    render(<CustomerGuaranteesBar />);
    openBox();
    await waitFor(() => expect(screen.getByTestId('cg-modal')).toBeInTheDocument());
    fireEvent.keyDown(document, { key: 'Escape' });
    await waitFor(() => expect(screen.queryByTestId('cg-modal')).not.toBeInTheDocument());

    openBox();
    await waitFor(() => expect(screen.getByTestId('cg-modal')).toBeInTheDocument());
    fireEvent.click(screen.getByTestId('cg-modal-close'));
    await waitFor(() => expect(screen.queryByTestId('cg-modal')).not.toBeInTheDocument());
    expect(screen.getByTestId('cg-bar')).toBeInTheDocument();
  });

  it('mở lại KHÔNG gọi API lần nữa (đã có dữ liệu rồi)', async () => {
    const spy = vi.spyOn(conversationApi, 'getCustomerGuarantees').mockResolvedValue(res);
    render(<CustomerGuaranteesBar />);
    openBox();
    await waitFor(() => expect(screen.getByTestId('cg-modal')).toBeInTheDocument());
    fireEvent.keyDown(document, { key: 'Escape' });
    await waitFor(() => expect(screen.queryByTestId('cg-modal')).not.toBeInTheDocument());
    openBox();
    await waitFor(() => expect(screen.getByTestId('cg-modal')).toBeInTheDocument());
    expect(spy).toHaveBeenCalledTimes(1);
  });

  it('KHÔNG lộ chi tiết nội bộ — endpoint khách vốn không trả, FE cũng không tự thêm', async () => {
    vi.spyOn(conversationApi, 'getCustomerGuarantees').mockResolvedValue(res);
    const { container } = render(<CustomerGuaranteesBar />);
    openBox();
    await waitFor(() => expect(screen.getByTestId('cg-modal')).toBeInTheDocument());
    for (const banned of ['ops_disburse', 'GATED_WHITELIST', 'test_', '.py', 'read_scope', 'proof_kind']) {
      expect(container.textContent).not.toContain(banned);
    }
  });
});
