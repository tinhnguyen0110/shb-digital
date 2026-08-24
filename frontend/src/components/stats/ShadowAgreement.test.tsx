// ShadowAgreement.test.tsx — S26 T26-2. Trọng tâm là BA nhánh bị nhầm lẫn thì thành nói dối:
//   rate=null (chưa đủ dữ liệu) ≠ rate=0 (0% thật) ≠ available=false (đọc sổ hỏng).
// Cộng thêm: mẫu số + rổ loại trừ + note của BE phải LUÔN nhìn thấy (D-134), không giấu tooltip.

import { render, screen, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, afterEach } from 'vitest';
import { ShadowAgreement } from './ShadowAgreement';
import { conversationApi } from '../../api';
import { ApiRequestError } from '../../api/client';
import type { ShadowAgreementResponse } from '../../types';

afterEach(() => vi.restoreAllMocks());

const base: ShadowAgreementResponse = {
  available: true,
  total_rows: 34,
  comparable_rows: 21,
  agreement_rate: 0.8095,
  agreed: 17,
  disagreed: 4,
  by_lane: [
    { machine_lane: 'green', comparable: 14, agreed: 12, disagreed: 2 },
    { machine_lane: 'red', comparable: 7, agreed: 5, disagreed: 2 },
  ],
  excluded: { auto_no_human: 9, machine_silent: 4 },
  note: 'agreement_rate chỉ tính trên dòng máy CÓ ý kiến… Đừng đọc NULL thành đồng thuận im lặng.',
};

const mock = (over: Partial<ShadowAgreementResponse> = {}) =>
  vi.spyOn(conversationApi, 'getShadowAgreement').mockResolvedValue({ ...base, ...over });

describe('ShadowAgreement — tỉ lệ LUÔN đi kèm mẫu số (D-134)', () => {
  it('có dữ liệu → hiện % + mẫu số so-được + tổng sổ + trùng/lệch', async () => {
    mock();
    render(<ShadowAgreement />);
    await waitFor(() => expect(screen.getByTestId('shadow-rate')).toHaveTextContent('81%'));
    const denom = screen.getByTestId('shadow-denominator');
    expect(denom).toHaveTextContent('21'); // mẫu số thật
    expect(denom).toHaveTextContent('34'); // tổng sổ
    expect(denom).toHaveTextContent(/trùng 17/);
    expect(denom).toHaveTextContent(/lệch 4/);
  });

  it('by_lane → bảng tách theo đề xuất của máy', async () => {
    mock();
    render(<ShadowAgreement />);
    await waitFor(() => expect(screen.getByTestId('shadow-bylane')).toBeInTheDocument());
    expect(screen.getByText('green')).toBeInTheDocument();
    expect(screen.getByText('red')).toBeInTheDocument();
  });

  it('by_lane rỗng → KHÔNG render bảng (không phải lỗi)', async () => {
    mock({ by_lane: [] });
    render(<ShadowAgreement />);
    await waitFor(() => expect(screen.getByTestId('shadow-denominator')).toBeInTheDocument());
    expect(screen.queryByTestId('shadow-bylane')).not.toBeInTheDocument();
  });
});

describe('ShadowAgreement — 3 nhánh KHÔNG được gộp', () => {
  it('rate=null → "chưa đủ dữ liệu so sánh", TUYỆT ĐỐI không hiện 0%', async () => {
    mock({ agreement_rate: null, comparable_rows: 0, agreed: 0, disagreed: 0, by_lane: [] });
    render(<ShadowAgreement />);
    await waitFor(() => expect(screen.getByTestId('shadow-nodata')).toBeInTheDocument());
    expect(screen.getByText(/chưa đủ dữ liệu so sánh/)).toBeInTheDocument();
    // điểm chốt: KHÔNG có "0%" ở bất kỳ đâu
    expect(screen.queryByText('0%')).not.toBeInTheDocument();
    expect(screen.queryByTestId('shadow-rate')).not.toBeInTheDocument();
    // vẫn phải nói rõ mẫu số đang là 0 và VÌ SAO
    expect(screen.getByTestId('shadow-denominator')).toHaveTextContent(/Chưa có dòng nào/);
  });

  it('rate=0 mà comparable>0 → 0% THẬT, phải hiện 0% (khác hẳn "chưa đủ dữ liệu")', async () => {
    mock({ agreement_rate: 0, comparable_rows: 5, agreed: 0, disagreed: 5, by_lane: [] });
    render(<ShadowAgreement />);
    await waitFor(() => expect(screen.getByTestId('shadow-rate')).toHaveTextContent('0%'));
    expect(screen.queryByTestId('shadow-nodata')).not.toBeInTheDocument();
    expect(screen.getByTestId('shadow-denominator')).toHaveTextContent('5');
  });

  it('available=false → báo ĐỌC SỔ HỎNG, KHÔNG vẽ số 0 nào (BE trả kèm toàn 0)', async () => {
    mock({ available: false, total_rows: 0, comparable_rows: 0, agreement_rate: null,
           agreed: 0, disagreed: 0, by_lane: [], excluded: { auto_no_human: 0, machine_silent: 0 } });
    render(<ShadowAgreement />);
    await waitFor(() => expect(screen.getByTestId('shadow-unavailable')).toBeInTheDocument());
    // không được render ô số / mẫu số / rổ loại trừ — mấy số 0 đó là RÁC, không phải dữ liệu
    expect(screen.queryByTestId('shadow-rate')).not.toBeInTheDocument();
    expect(screen.queryByTestId('shadow-nodata')).not.toBeInTheDocument();
    expect(screen.queryByTestId('shadow-denominator')).not.toBeInTheDocument();
    expect(screen.queryByTestId('shadow-excluded')).not.toBeInTheDocument();
  });

  it('lỗi API → alert, KHÔNG render ô số rỗng (rỗng trông y như "chưa có dữ liệu")', async () => {
    vi.spyOn(conversationApi, 'getShadowAgreement').mockRejectedValue(new ApiRequestError(500, null, 'boom'));
    render(<ShadowAgreement />);
    await waitFor(() => expect(screen.getByTestId('shadow-error')).toBeInTheDocument());
    expect(screen.queryByTestId('shadow-rate')).not.toBeInTheDocument();
    expect(screen.queryByTestId('shadow-denominator')).not.toBeInTheDocument();
  });
});

describe('ShadowAgreement — rổ loại trừ + note', () => {
  it('hiện từng rổ kèm chú thích; auto_no_human PHẢI nói rõ "không phải người đồng ý"', async () => {
    mock();
    render(<ShadowAgreement />);
    await waitFor(() => expect(screen.getByTestId('shadow-excluded')).toBeInTheDocument());
    const box = screen.getByTestId('shadow-excluded');
    expect(box).toHaveTextContent(/13 dòng/); // 9 + 4, mẫu số của phần BỊ LOẠI cũng phải tự báo
    expect(box).toHaveTextContent(/Máy tự quyết, chưa ai lật/);
    expect(box).toHaveTextContent(/KHÔNG phải người xem rồi đồng ý/);
    expect(box).toHaveTextContent(/Máy không có ý kiến/);
  });

  it('rổ LẠ (BE thêm sau) → vẫn hiện SỐ + tên khoá, không nuốt mất', async () => {
    mock({ excluded: { auto_no_human: 1, machine_silent: 0, ro_moi_toanh: 7 } as never });
    render(<ShadowAgreement />);
    await waitFor(() => expect(screen.getByTestId('shadow-excluded')).toBeInTheDocument());
    expect(screen.getByTestId('shadow-excluded')).toHaveTextContent(/ro_moi_toanh/);
    expect(screen.getByTestId('shadow-excluded')).toHaveTextContent(/7/);
  });

  it('note của BE hiện NGUYÊN VĂN, không giấu sau tooltip', async () => {
    mock();
    render(<ShadowAgreement />);
    await waitFor(() => expect(screen.getByTestId('shadow-note')).toBeInTheDocument());
    expect(screen.getByTestId('shadow-note')).toHaveTextContent(/Đừng đọc NULL thành đồng thuận im lặng/);
  });

  it('tỉ lệ nhỏ (<10%) giữ 1 chữ số thập phân — 0.4% không được làm tròn thành 0%', async () => {
    mock({ agreement_rate: 0.004, comparable_rows: 250, agreed: 1, disagreed: 249, by_lane: [] });
    render(<ShadowAgreement />);
    await waitFor(() => expect(screen.getByTestId('shadow-rate')).toHaveTextContent('0.4%'));
  });
});
