// CardRenderer.test.tsx — 7 card type render + citation chip + defensive N3
// (value mixed, pass nullable, field thiếu, type lạ default branch).
import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { CardRenderer } from './CardRenderer';
import type { Card } from '../../types';

function card(type: string, extra: Partial<Card> = {}): Card {
  return { id: 'c1', conv_id: 'x', task_id: 't1', type, ts: '2026-01-01', ...extra };
}

describe('CardRenderer — 7 type', () => {
  it('metric: value MIXED (number+string), pass NULLABLE, source→chip', () => {
    const c = card('metric', {
      title: 'Chỉ số', items: [
        { name: 'DSCR', value: 3.709, threshold: '>= 1.2', pass: true, source: 'credit_assess' },
        { name: 'Tổng nợ', value: '300,000,000 VND', threshold: 'N/A', pass: null, source: 'cust_get' },
      ],
    });
    render(<CardRenderer card={c} />);
    expect(screen.getByText('3.709')).toBeInTheDocument();           // number render
    expect(screen.getByText('300,000,000 VND')).toBeInTheDocument(); // string render (không .toFixed vỡ)
    expect(screen.getByText(/✓ Đạt/)).toBeInTheDocument();           // pass=true badge
    // pass=null → KHÔNG badge cho dòng Tổng nợ (chỉ 1 badge Đạt tồn tại)
    expect(screen.queryAllByText(/Đạt|Không đạt/).length).toBe(1);
    expect(screen.getByTestId('cite-credit_assess')).toBeInTheDocument();
  });

  it('checklist: status ok/missing/risk render mark', () => {
    const c = card('checklist', { items: [
      { item: 'Giấy tờ đủ', status: 'ok' },
      { item: 'Thiếu sao kê', status: 'missing', note: 'cần bổ sung' },
    ] });
    render(<CardRenderer card={c} />);
    expect(screen.getByText('Giấy tờ đủ')).toBeInTheDocument();
    expect(screen.getByText('Thiếu sao kê')).toBeInTheDocument();
    expect(screen.getByText('cần bổ sung')).toBeInTheDocument();
  });

  it('options: recommended đóng khung', () => {
    const c = card('options', { recommended: 'Gói A', items: [
      { name: 'Gói A', rate: '9%', tenor: '24 tháng' },
      { name: 'Gói B', rate: '11%' },
    ] });
    render(<CardRenderer card={c} />);
    expect(screen.getByText('Gói A')).toBeInTheDocument();
    expect(screen.getByText('9%')).toBeInTheDocument();
  });

  it('timeline: steps + total_days', () => {
    const c = card('timeline', { total_days: 5, items: [
      { step: 'Thẩm định', owner: 'Credit', eta: '2 ngày' },
      { step: 'Giải ngân', owner: 'Ops' },
    ] });
    render(<CardRenderer card={c} />);
    expect(screen.getByText('Thẩm định')).toBeInTheDocument();
    expect(screen.getByText(/Tổng: 5 ngày/)).toBeInTheDocument();
  });

  it('case_file: items + flags', () => {
    const c = card('case_file', { items: [{ label: 'Khách', value: 'DN X' }], flags: ['Nợ xấu'] });
    render(<CardRenderer card={c} />);
    expect(screen.getByText('DN X')).toBeInTheDocument();
    expect(screen.getByText(/Nợ xấu/)).toBeInTheDocument();
  });

  it('document: sections + sources chip', () => {
    const c = card('document', { items: [{ section: 'Kết luận', content: 'Đồng ý' }], sources: ['credit_assess'] });
    render(<CardRenderer card={c} />);
    expect(screen.getByText('Kết luận')).toBeInTheDocument();
    expect(screen.getByTestId('cite-credit_assess')).toBeInTheDocument();
  });

  it('approval: render ApprovalPanel (T3-3 — chi tiết ở ApprovalPanel.test)', () => {
    render(<CardRenderer card={card('approval', { approval_id: 'a1', status: 'pending', items: [] })} onDecide={() => {}} />);
    expect(screen.getByTestId('card-approval')).toBeInTheDocument();
  });
});

describe('CardRenderer — defensive N3', () => {
  it('type LẠ → default branch render thô, KHÔNG crash', () => {
    const c = card('risk_matrix_v9', { items: [{ foo: 'bar' }] });
    render(<CardRenderer card={c} />);
    expect(screen.getByTestId('card-risk_matrix_v9')).toBeInTheDocument();
    expect(screen.getByText(/foo/)).toBeInTheDocument(); // JSON thô
  });

  it('card thiếu items → render title + empty, không crash', () => {
    render(<CardRenderer card={card('metric', { title: 'Trống' })} />);
    expect(screen.getByText('Trống')).toBeInTheDocument();
    expect(screen.getByText(/chưa có nội dung/)).toBeInTheDocument();
  });

  it('metric thiếu field trong item → render fallback, không crash', () => {
    const c = card('metric', { items: [{ name: 'X' }] }); // thiếu value/pass/source
    render(<CardRenderer card={c} />);
    expect(screen.getByText('X')).toBeInTheDocument();
    expect(screen.queryByText(/Đạt/)).not.toBeInTheDocument(); // pass thiếu → không badge
  });

  it('citation chip bấm → onCite được gọi với (taskId, source)', () => {
    const onCite = vi.fn();
    const c = card('metric', { items: [{ name: 'DSCR', value: 1, source: 'tool_x' }] });
    render(<CardRenderer card={c} onCite={onCite} />);
    fireEvent.click(screen.getByTestId('cite-tool_x'));
    expect(onCite).toHaveBeenCalledWith('t1', 'tool_x');
  });

  // DF-A-05-FE (spec mới, evidence prod): render tolerant shape tự do {name,detail,status,assignee}.
  it('DF-A-05: shape chuẩn {step,owner,eta} → hiện step + meta (không regression card C019)', () => {
    const c = card('timeline', { items: [{ step: 'Thẩm định tín dụng', owner: 'Tín dụng', eta: '2 ngày' }] });
    render(<CardRenderer card={c} />);
    expect(screen.getByText('Thẩm định tín dụng')).toBeInTheDocument();
    expect(screen.getByText('Tín dụng')).toBeInTheDocument();
    expect(screen.getByText('2 ngày')).toBeInTheDocument();
  });

  it('DF-A-05: shape PROD {name,detail,status,assignee} → title + mô tả detail + meta chips (KHÔNG trống)', () => {
    const c = card('timeline', { items: [
      { name: 'Bước 1', detail: 'Thu thập CCCD/CMTND bản gốc (bắt buộc)', status: 'pending', assignee: 'Điều phối viên/Khách hàng' },
    ] });
    render(<CardRenderer card={c} />);
    expect(screen.getByText('Bước 1')).toBeInTheDocument();
    expect(screen.getByText(/Thu thập CCCD\/CMTND bản gốc/)).toBeInTheDocument(); // detail KHÔNG bị vứt
    expect(screen.getByText('pending')).toBeInTheDocument(); // status chip
    expect(screen.getByText('Điều phối viên/Khách hàng')).toBeInTheDocument(); // assignee chip
  });

  it('DF-A-05: item chỉ detail (không step/name) → detail làm title, không trống', () => {
    const c = card('timeline', { items: [{ detail: 'Xác nhận cư trú', foo: 'công an' }] });
    render(<CardRenderer card={c} />);
    expect(screen.getByText('Xác nhận cư trú')).toBeInTheDocument();
    expect(screen.getByText(/công an/)).toBeInTheDocument(); // field lạ nối vào mô tả, không vứt
  });

  it('DF-A-05: item RỖNG hẳn → "(chưa có mô tả)", không trống', () => {
    const c = card('timeline', { items: [{}] });
    render(<CardRenderer card={c} />);
    expect(screen.getByText('(chưa có mô tả)')).toBeInTheDocument();
  });

  // DF-A-06: metric header cột (Thực tế/Ngưỡng) + label-map dịch thuật ngữ.
  it('DF-A-06: metric có threshold → header cột Thực tế + Ngưỡng phân tách', () => {
    const c = card('metric', { items: [{ name: 'DSCR', value: '1.5', threshold: '≥ 1.2', pass: true }] });
    render(<CardRenderer card={c} />);
    expect(screen.getByText('Thực tế')).toBeInTheDocument();
    expect(screen.getByText('Ngưỡng')).toBeInTheDocument();
  });

  it('DF-A-06: label-map dịch thuật ngữ trong ngoặc (Identity→Định danh); tên lạ pass-through', () => {
    const c = card('metric', { items: [
      { name: 'Nhân thân (Identity)', value: 'YELLOW', pass: false },
      { name: 'Chỉ số lạ XYZ', value: '1', pass: true },
    ] });
    render(<CardRenderer card={c} />);
    expect(screen.getByText('Nhân thân (Định danh)')).toBeInTheDocument(); // dịch
    expect(screen.getByText('Chỉ số lạ XYZ')).toBeInTheDocument(); // giữ nguyên
  });

  // T-cite (EVAL-Q02 finding): basis="declared"|"verified"|thiếu — TRỤC RIÊNG với pass, 3 nhánh.
  describe('metric — basis (lời khai vs xác minh, EVAL-Q02)', () => {
    it('thiếu field basis → render Y HỆT trước đây, KHÔNG có badge ⚠ Kê khai (backward-compat card cũ)', () => {
      const c = card('metric', { items: [{ name: 'Lương tháng', value: '45.000.000 VND', pass: true, source: 'cust_get' }] });
      render(<CardRenderer card={c} />);
      expect(screen.getByText('45.000.000 VND')).toBeInTheDocument();
      expect(screen.getByText(/✓ Đạt/)).toBeInTheDocument();
      expect(screen.queryByText(/Kê khai/)).not.toBeInTheDocument();
    });

    it('basis="declared" → badge ⚠ Kê khai hiện CẠNH giá trị, KHÔNG thay/xoá badge pass', () => {
      const c = card('metric', { items: [
        { name: 'Lương tháng', value: '45.000.000 VND', pass: true, source: 'cust_get', basis: 'declared' },
      ] });
      render(<CardRenderer card={c} />);
      expect(screen.getByText('45.000.000 VND')).toBeInTheDocument();
      expect(screen.getByText(/✓ Đạt/)).toBeInTheDocument(); // pass giữ nguyên — 2 trục KHÔNG gộp
      expect(screen.getByText(/Kê khai/)).toBeInTheDocument();
    });

    it('basis="verified" → KHÔNG có badge Kê khai (chỉ "declared" mới cảnh báo)', () => {
      const c = card('metric', { items: [
        { name: 'CIC', value: 'Nhóm 1', pass: true, source: 'credit_cic_get', basis: 'verified' },
      ] });
      render(<CardRenderer card={c} />);
      expect(screen.getByText(/✓ Đạt/)).toBeInTheDocument();
      expect(screen.queryByText(/Kê khai/)).not.toBeInTheDocument();
    });

    it('basis="declared" + pass=false → vẫn hiện cả 2 badge (Không đạt + Kê khai), không loại trừ nhau', () => {
      const c = card('metric', { items: [
        { name: 'DSCR', value: 0.9, pass: false, threshold: '>= 1.2', basis: 'declared' },
      ] });
      render(<CardRenderer card={c} />);
      expect(screen.getByText(/✗ Không đạt/)).toBeInTheDocument();
      expect(screen.getByText(/Kê khai/)).toBeInTheDocument();
    });
  });

  // T-glossary (D-71): persona-aware — bank giữ thuật ngữ raw, customer dịch. Citation pill dịch CẢ 2 cửa.
  describe('metric — persona-aware term/status (T-glossary)', () => {
    it('persona bank (mặc định) → tên chỉ tiêu + value enum GIỮ RAW (RM muốn thấy thuật ngữ gốc)', () => {
      const c = card('metric', { items: [{ name: 'DSCR', value: 'eligible', pass: true, source: 'credit_assess' }] });
      render(<CardRenderer card={c} />);
      expect(screen.getByText('DSCR')).toBeInTheDocument();
      expect(screen.getByText('eligible')).toBeInTheDocument();
      expect(screen.queryByText('Khả năng trả nợ')).not.toBeInTheDocument();
      expect(screen.queryByText('Đủ điều kiện')).not.toBeInTheDocument();
    });

    it('persona customer + tên CHỈ chứa thuật ngữ trần → dịch hẳn; value enum biết → dịch hẳn', () => {
      const c = card('metric', { items: [{ name: 'DSCR', value: 'eligible', pass: true, source: 'credit_assess' }] });
      render(<CardRenderer card={c} persona="customer" />);
      expect(screen.getByText('Khả năng trả nợ')).toBeInTheDocument();
      expect(screen.getByText('Đủ điều kiện')).toBeInTheDocument();
      expect(screen.queryByText('DSCR')).not.toBeInTheDocument();
    });

    it('persona customer + tên có câu chữ khác quanh thuật ngữ → GIỮ NGUYÊN (N3, tránh mangle câu agent tự soạn)', () => {
      const c = card('metric', { items: [{ name: 'DSCR vượt xa ngưỡng yêu cầu', value: 1.9, pass: true }] });
      render(<CardRenderer card={c} persona="customer" />);
      expect(screen.getByText('DSCR vượt xa ngưỡng yêu cầu')).toBeInTheDocument();
    });

    it('persona customer + value là SỐ (không phải enum string) → renderValue bình thường, KHÔNG đụng', () => {
      const c = card('metric', { items: [{ name: 'DSCR', value: 1.513, pass: true }] });
      render(<CardRenderer card={c} persona="customer" />);
      expect(screen.getByText('1.513')).toBeInTheDocument();
    });

    it('persona customer + KHOÁ LẠ (tên/value không có trong glossary) → fallback nguyên bản, không nuốt', () => {
      const c = card('metric', { items: [{ name: 'Chỉ số lạ ABC', value: 'trạng_thái_mới_lạ', pass: true }] });
      render(<CardRenderer card={c} persona="customer" />);
      expect(screen.getByText('Chỉ số lạ ABC')).toBeInTheDocument();
      expect(screen.getByText('trạng_thái_mới_lạ')).toBeInTheDocument();
    });

    it('citation pill: hiện nhãn Việt CẢ HAI persona, nhưng data-testid + onCite vẫn dùng tên tool THÔ (không đứt trace)', () => {
      const onCite = vi.fn();
      const c = card('metric', { items: [{ name: 'X', value: 1, source: 'cust_get' }] });
      const { rerender } = render(<CardRenderer card={c} onCite={onCite} persona="bank" />);
      expect(screen.getByTestId('cite-cust_get')).toHaveTextContent('Tra hồ sơ khách hàng');
      fireEvent.click(screen.getByTestId('cite-cust_get'));
      expect(onCite).toHaveBeenCalledWith('t1', 'cust_get'); // key trace vẫn raw
      rerender(<CardRenderer card={c} onCite={onCite} persona="customer" />);
      expect(screen.getByTestId('cite-cust_get')).toHaveTextContent('Tra hồ sơ khách hàng'); // giống bank — pill dịch cả 2 cửa
    });
  });
});
