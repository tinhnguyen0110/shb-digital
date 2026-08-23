// CiteTrace.test.tsx — T-cite (EVAL-Q02): citation chip trỏ về tool-call gốc thật (SPEC §6).
// 4 nhánh: loading → found (input/output) → not-found (0 dòng khớp) → lỗi (403/network, tolerant).
import { render, screen, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, afterEach } from 'vitest';
import { CiteTrace } from './CiteTrace';
import { conversationApi } from '../api';
import type { AuditRow } from '../types';

afterEach(() => { vi.restoreAllMocks(); });

function row(over: Partial<AuditRow> = {}): AuditRow {
  return { id: 'au1', task_id: 't1', conv_id: 'c1', ts: '2026-08-23T06:17:36', actor: 'credit', tool: 'cust_get', input: { id: 'C902' }, output: { income: 45_000_000 }, cost: null, ...over };
}

describe('CiteTrace', () => {
  it('taskId có → gọi auditByTask, lọc đúng tool, hiện input/output thật', async () => {
    vi.spyOn(conversationApi, 'auditByTask').mockResolvedValue([row(), row({ id: 'au2', tool: 'credit_assess' })]);
    render(<CiteTrace source="cust_get" taskId="t1" convId="c1" onClose={() => {}} />);
    expect(screen.getByText(/Đang tra/)).toBeInTheDocument();
    await waitFor(() => expect(screen.getByText(/"id": "C902"/)).toBeInTheDocument());
    expect(screen.getByText(/"income": 45000000/)).toBeInTheDocument();
    expect(conversationApi.auditByTask).toHaveBeenCalledWith('t1');
    // chỉ 1 dòng khớp tool cust_get (dòng credit_assess bị lọc bỏ) — không lẫn tool khác
    expect(screen.queryByText(/2026-08-23 06:17:36/)).toBeInTheDocument();
  });

  it('taskId=null (card Main) → gọi auditByConv thay vì auditByTask', async () => {
    const spyConv = vi.spyOn(conversationApi, 'auditByConv').mockResolvedValue([row({ task_id: null, actor: 'main' })]);
    const spyTask = vi.spyOn(conversationApi, 'auditByTask');
    render(<CiteTrace source="cust_get" taskId={null} convId="c1" onClose={() => {}} />);
    await waitFor(() => expect(screen.getByText(/"id": "C902"/)).toBeInTheDocument());
    expect(spyConv).toHaveBeenCalledWith('c1');
    expect(spyTask).not.toHaveBeenCalled();
  });

  it('không tìm thấy lần gọi nào khớp tool → thông báo rõ, không giả vờ có dữ liệu', async () => {
    vi.spyOn(conversationApi, 'auditByTask').mockResolvedValue([row({ tool: 'other_tool' })]);
    render(<CiteTrace source="cust_get" taskId="t1" convId="c1" onClose={() => {}} />);
    await waitFor(() => expect(screen.getByText(/Không tìm thấy lần gọi/)).toBeInTheDocument());
  });

  it('fetch lỗi (403 quyền hạn / network) → fallback graceful, KHÔNG crash', async () => {
    vi.spyOn(conversationApi, 'auditByTask').mockRejectedValue(new Error('403'));
    render(<CiteTrace source="cust_get" taskId="t1" convId="c1" onClose={() => {}} />);
    await waitFor(() => expect(screen.getByText(/Không tra được nhật ký tool-call/)).toBeInTheDocument());
  });

  it('convId rỗng + taskId=null → báo không tra được thay vì gọi API với id rỗng', () => {
    const spyConv = vi.spyOn(conversationApi, 'auditByConv');
    render(<CiteTrace source="cust_get" taskId={null} convId="" onClose={() => {}} />);
    expect(screen.getByText(/chưa có mã/)).toBeInTheDocument();
    expect(spyConv).not.toHaveBeenCalled();
  });

  it('bấm nút đóng → onClose được gọi', () => {
    vi.spyOn(conversationApi, 'auditByTask').mockResolvedValue([]);
    const onClose = vi.fn();
    render(<CiteTrace source="cust_get" taskId="t1" convId="c1" onClose={onClose} />);
    screen.getByLabelText('Đóng').click();
    expect(onClose).toHaveBeenCalled();
  });
});
