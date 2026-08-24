// CustomerGuarantees.test.tsx — S23 T23-1a-fe, bản gọn khách. Trọng tâm: chỉ lộ claim_vi (KHÔNG
// tên tool/bảng/test), wording chưa chốt PHẢI có placeholder [[WORDING-PENDING]] nhìn thấy được
// (không được lỡ ship chữ thật khi chưa duyệt), và guarantees:[] không bị ẩn đi cho đẹp.
import { render, screen, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, afterEach } from 'vitest';
import { CustomerGuarantees } from './CustomerGuarantees';
import { conversationApi } from '../api';
import type { AgentSurface } from '../types';

afterEach(() => vi.restoreAllMocks());

const surface: AgentSurface = {
  generated_at: '2026-08-24T15:00:00Z',
  roles: [{
    role: 'operations',
    tools: [{
      name: 'ops_disburse', desc: 'x', params: [], write: true, declared_read_only: true, access_guard: 'gated', access_guard_detail: null,
      mismatch: true, gated: true, tables: ['loans'], tables_source: 'sql-static', tables_known: true, tables_possibly_incomplete: false,
      tables_provenance: { direct: ['loans'], via_calls: [] },
    }],
  }],
  roles_failed_names: [],
  common_retrieval_tools: [],
  vo_tools: [],
  vo_tools_note: '',
  guarantees: [
    { claim_vi: 'Không tự giải ngân', mechanism: 'GATED_WHITELIST', proof_kind: 'door', proof_tests: ['backend/tests/test_gated.py::test_x'] },
    { claim_vi: 'Không đọc hồ sơ người khác', mechanism: 'read_scope_refusal', proof_kind: 'door', proof_tests: ['backend/tests/test_cross_owner_guard_t94.py::test_y'] },
  ],
  proof_kind_legend: { door: 'Chặn khi thử qua cửa thật.', surface_scan: 'Quét toàn bộ bề mặt REGISTRY.' },
  counters: { tools_total: 1, tools_gated: 1, tables_unresolved: 0, tables_partial: 0, mismatches: 1, roles_failed: 0 },
};

describe('CustomerGuarantees — bản gọn khách (S23 T23-1a-fe)', () => {
  it('hiện claim_vi của mọi guarantee — KHÔNG lộ tên tool/bảng/test nội bộ', async () => {
    vi.spyOn(conversationApi, 'getAgentSurface').mockResolvedValue(surface);
    render(<CustomerGuarantees />);
    await waitFor(() => expect(screen.getByText(/Không tự giải ngân/)).toBeInTheDocument());
    expect(screen.getByText(/Không đọc hồ sơ người khác/)).toBeInTheDocument();
    // Cấm lộ: tên tool, tên bảng, test id — đây là dữ liệu NỘI BỘ, khách không cần và không nên thấy
    expect(screen.queryByText(/ops_disburse/)).not.toBeInTheDocument();
    expect(screen.queryByText(/GATED_WHITELIST/)).not.toBeInTheDocument();
    expect(screen.queryByText(/test_gated\.py/)).not.toBeInTheDocument();
    expect(screen.queryByText(/loans/)).not.toBeInTheDocument();
  });

  it('câu chữ CHƯA chốt → có placeholder [[WORDING-PENDING]] nhìn thấy được (không lỡ ship chữ thật)', async () => {
    vi.spyOn(conversationApi, 'getAgentSurface').mockResolvedValue(surface);
    render(<CustomerGuarantees />);
    await waitFor(() => expect(screen.getByText(/\[\[WORDING-PENDING/)).toBeInTheDocument());
  });

  it('guarantees:[] → nói rõ chưa có bảo đảm nào, KHÔNG ẩn khối đi', async () => {
    vi.spyOn(conversationApi, 'getAgentSurface').mockResolvedValue({ ...surface, guarantees: [] });
    render(<CustomerGuarantees />);
    await waitFor(() => expect(screen.getByText(/WORDING-PENDING.*chưa có bảo đảm/)).toBeInTheDocument());
  });

  it('lỗi API → hiện thông báo lỗi (placeholder), không throw, không render danh sách rỗng-im-lặng', async () => {
    vi.spyOn(conversationApi, 'getAgentSurface').mockRejectedValue(new Error('network'));
    render(<CustomerGuarantees />);
    await waitFor(() => expect(screen.getByRole('alert')).toBeInTheDocument());
  });
});
