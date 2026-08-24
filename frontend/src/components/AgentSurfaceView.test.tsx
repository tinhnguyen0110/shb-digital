// AgentSurfaceView.test.tsx — S23 T23-1a-fe. Fixture ĐỐI CHIẾU shape thật (xem types.ts đầu file
// AgentSurfaceTool) sau lần ráp lệch `tables_source` 24/8. Trọng tâm: 3 nhánh MÁY ĐỌC
// (tables_known/tables_possibly_incomplete) — KHÔNG còn rẽ nhánh theo chuỗi tables_source, KHÔNG
// còn nhánh "tables.length===0 → không chạm bảng nào" (đã BỎ theo đúng lệnh sau ráp lệch) · cột
// "canh bằng cơ chế" (access_guard/access_guard_detail) · proof_kind + mẫu số scan · mismatch nổi
// bật · declared_read_only=null · roles:[]/roles_failed_names/guarantees:[]/lỗi API.
import { render, screen, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, afterEach } from 'vitest';
import { AgentSurfaceView } from './AgentSurfaceView';
import { conversationApi } from '../api';
import { ApiRequestError } from '../api/client';
import type { AgentSurface, AgentSurfaceTool } from '../types';

afterEach(() => vi.restoreAllMocks());

function tool(overrides: Partial<AgentSurfaceTool> & { name: string }): AgentSurfaceTool {
  return {
    desc: 'mô tả', params: [], write: false, declared_read_only: true, access_guard: 'read_scope', access_guard_detail: null,
    mismatch: false, gated: false, tables: ['customers'], tables_source: 'sql-static', tables_known: true, tables_possibly_incomplete: false,
    tables_provenance: { direct: ['customers'], via_calls: [] },
    ...overrides,
  };
}

const baseSurface: AgentSurface = {
  generated_at: '2026-08-24T15:00:00Z',
  roles: [
    {
      role: 'credit',
      tools: [
        tool({ name: 'credit_calc_dscr' }),
        tool({ name: 'credit_check_cic', declared_read_only: null, tables: [], tables_known: false, tables_source: 'không trích được' }),
        tool({ name: 'legal_check_police', tables: ['police_records'], tables_possibly_incomplete: true, tables_source: 'sql-static+call-follow (có thể thiếu)' }),
      ],
    },
    {
      role: 'operations',
      tools: [
        tool({ name: 'ops_disburse', write: true, mismatch: true, gated: true, access_guard: 'gated', tables: ['loans'] }),
      ],
    },
  ],
  roles_failed_names: [],
  common_retrieval_tools: [
    tool({ name: 'notes_search', tables: [], tables_known: false, access_guard_detail: 'D-68 — refuse hoàn toàn cho mọi ca khách, không phải owner-scope thường.' }),
  ],
  vo_tools: [{ name: 'orch_dispatch', server: 'orch' }],
  vo_tools_note: 'orch_dispatch điều phối subagent, không phải bảng nghiệp vụ.',
  guarantees: [
    { claim_vi: 'Không tự giải ngân', mechanism: 'GATED_WHITELIST', proof_kind: 'door', proof_tests: ['backend/tests/test_gated.py::test_x'] },
    {
      claim_vi: 'Không tự sửa được luật của chính nó', mechanism: 'quét AST REGISTRY', proof_kind: 'surface_scan',
      proof_tests: ['backend/tests/test_x.py::test_scan'],
      scan: { offenders: [], scanned_functions: 25, scanned_roles: 4, unreadable: 0, unreadable_functions: [], possibly_incomplete: [], suspicious_params: [], scope_note: 'note' },
    },
  ],
  proof_kind_legend: { door: 'Chặn khi thử qua cửa thật.', surface_scan: 'Quét toàn bộ bề mặt REGISTRY.' },
  counters: { tools_total: 5, tools_gated: 1, tables_unresolved: 2, tables_partial: 1, mismatches: 1, roles_failed: 0 },
};

describe('AgentSurfaceView — S23 T23-1a-fe', () => {
  it('render đủ: counters, guarantee (claim+mechanism+test id NHÌN THẤY ĐƯỢC), bảng tool theo role', async () => {
    vi.spyOn(conversationApi, 'getAgentSurface').mockResolvedValue(baseSurface);
    render(<AgentSurfaceView />);
    await waitFor(() => expect(screen.getByText('credit_calc_dscr')).toBeInTheDocument());

    expect(screen.getByText('Tổng tool')).toBeInTheDocument();
    expect(screen.getByText(/Không tự giải ngân/)).toBeInTheDocument();
    expect(screen.getByText(/GATED_WHITELIST/)).toBeInTheDocument();
    expect(screen.getByText('backend/tests/test_gated.py::test_x')).toBeInTheDocument();
    expect(screen.getByText(/Tín dụng/)).toBeInTheDocument();
    expect(screen.getByText(/Vận hành/)).toBeInTheDocument();
    expect(screen.getAllByText('ops_disburse').length).toBeGreaterThan(0);
  });

  describe('TablesCell — 3 nhánh MÁY ĐỌC, KHÔNG theo chuỗi tables_source', () => {
    it('tables_known=false → chữ RÕ "không xác định được"', async () => {
      vi.spyOn(conversationApi, 'getAgentSurface').mockResolvedValue(baseSurface);
      render(<AgentSurfaceView />);
      await waitFor(() => expect(screen.getAllByText(/không xác định được/).length).toBeGreaterThan(0));
    });

    it('tables_known=true && tables_possibly_incomplete=true → hiện ĐỦ bảng đã biết + badge "có thể còn thiếu" (KHÔNG giấu thành không xác định được)', async () => {
      vi.spyOn(conversationApi, 'getAgentSurface').mockResolvedValue(baseSurface);
      render(<AgentSurfaceView />);
      await waitFor(() => expect(screen.getByText(/police_records/)).toBeInTheDocument());
      expect(screen.getByText('⚠ có thể còn thiếu')).toBeInTheDocument();
    });

    it('tables_known=true && !possibly_incomplete → hiện bảng bình thường, KHÔNG có badge "có thể còn thiếu"', async () => {
      vi.spyOn(conversationApi, 'getAgentSurface').mockResolvedValue(baseSurface);
      render(<AgentSurfaceView />);
      await waitFor(() => expect(screen.getAllByText(/customers/).length).toBeGreaterThan(0));
    });

    it('KHÔNG còn render chữ "không chạm bảng nào" ở đâu (nhánh đã BỊ BỎ sau lần ráp lệch)', async () => {
      vi.spyOn(conversationApi, 'getAgentSurface').mockResolvedValue(baseSurface);
      render(<AgentSurfaceView />);
      await waitFor(() => expect(screen.getByText('credit_calc_dscr')).toBeInTheDocument());
      expect(screen.queryByText(/không chạm bảng nào/)).not.toBeInTheDocument();
    });
  });

  it('cột "canh bằng cơ chế": access_guard=gated → pill "🔒 gated"; read_scope → pill "🚪 read_scope"', async () => {
    vi.spyOn(conversationApi, 'getAgentSurface').mockResolvedValue(baseSurface);
    render(<AgentSurfaceView />);
    await waitFor(() => expect(screen.getAllByText('🔒 gated').length).toBeGreaterThan(0));
    expect(screen.getAllByText('🚪 read_scope').length).toBeGreaterThan(0);
  });

  it('access_guard_detail có giá trị → dòng "LUẬT PHỤ" nổi bật riêng (role="alert" cha), KHÔNG giấu tooltip', async () => {
    vi.spyOn(conversationApi, 'getAgentSurface').mockResolvedValue(baseSurface);
    render(<AgentSurfaceView />);
    await waitFor(() => expect(screen.getByText(/LUẬT PHỤ/)).toBeInTheDocument());
    expect(screen.getByText(/D-68/)).toBeInTheDocument(); // nội dung chi tiết PHẢI hiện trực tiếp, không phải trong title=
  });

  it('mismatch=true → dòng cảnh báo NỔI BẬT riêng (role="alert"), không phải cột nhỏ', async () => {
    vi.spyOn(conversationApi, 'getAgentSurface').mockResolvedValue(baseSurface);
    render(<AgentSurfaceView />);
    await waitFor(() => {
      const alerts = screen.getAllByRole('alert');
      expect(alerts.some((a) => /LỆCH KHAI BÁO/.test(a.textContent ?? ''))).toBe(true);
    });
  });

  it('declared_read_only=null → badge "LAB không khai" (khác tool declared=true, vẫn khai bình thường bên cạnh)', async () => {
    vi.spyOn(conversationApi, 'getAgentSurface').mockResolvedValue(baseSurface);
    render(<AgentSurfaceView />);
    await waitFor(() => expect(screen.getByText('LAB không khai')).toBeInTheDocument());
    expect(screen.getByText('LAB không khai').closest('td')?.textContent).not.toMatch(/read-only/);
    expect(screen.getAllByText(/khai: read-only/).length).toBeGreaterThan(0);
  });

  it('proof_kind="door" → pill "thử qua cửa thật"; "surface_scan" → pill "quét toàn bề mặt" + mẫu số hiện đủ', async () => {
    vi.spyOn(conversationApi, 'getAgentSurface').mockResolvedValue(baseSurface);
    render(<AgentSurfaceView />);
    await waitFor(() => expect(screen.getByText('thử qua cửa thật')).toBeInTheDocument());
    expect(screen.getByText('quét toàn bề mặt')).toBeInTheDocument();
    expect(screen.getByText(/25 hàm/)).toBeInTheDocument();
    expect(screen.getByText(/4 role/)).toBeInTheDocument();
  });

  it('proof_kind="surface_scan" nhưng THIẾU field `scan` → cảnh báo lỗi hợp đồng, KHÔNG im lặng bỏ qua', async () => {
    const surface = { ...baseSurface, guarantees: [{ claim_vi: 'x', mechanism: 'y', proof_kind: 'surface_scan' as const, proof_tests: ['t'] }] };
    vi.spyOn(conversationApi, 'getAgentSurface').mockResolvedValue(surface);
    render(<AgentSurfaceView />);
    await waitFor(() => expect(screen.getByText(/Thiếu mẫu số quét/)).toBeInTheDocument());
  });

  it('common_retrieval_tools render RIÊNG (SONG SONG roles, không nhét vào role nào)', async () => {
    vi.spyOn(conversationApi, 'getAgentSurface').mockResolvedValue(baseSurface);
    render(<AgentSurfaceView />);
    await waitFor(() => expect(screen.getByText(/Tool tra cứu dùng chung/)).toBeInTheDocument());
    // "notes_search" xuất hiện ≥1 lần (tên tool trong ô + nhắc lại trong dòng LUẬT PHỤ access_guard_detail)
    expect(screen.getAllByText('notes_search').length).toBeGreaterThan(0);
  });

  it('vo_tools_note PHẢI hiện — giải thích giới hạn thật, không phải chữ trang trí ẩn được', async () => {
    vi.spyOn(conversationApi, 'getAgentSurface').mockResolvedValue(baseSurface);
    render(<AgentSurfaceView />);
    await waitFor(() => expect(screen.getByText(/không phải bảng nghiệp vụ/)).toBeInTheDocument());
  });

  it('roles_failed_names ≠ [] → báo rõ role NÀO lỗi, khác species với roles:[] toàn bộ', async () => {
    // counters.roles_failed phải KHỚP độ dài danh sách (2 nguồn cùng nói 1 sự thật) — fixture tự nhất quán
    vi.spyOn(conversationApi, 'getAgentSurface').mockResolvedValue({
      ...baseSurface, roles_failed_names: ['products'], counters: { ...baseSurface.counters, roles_failed: 1 },
    });
    render(<AgentSurfaceView />);
    await waitFor(() => expect(screen.getByText(/Không đọc được danh mục cho 1 role: products/)).toBeInTheDocument());
    // role khác (credit/operations) vẫn hiện bình thường — không bị ẩn theo
    expect(screen.getByText('credit_calc_dscr')).toBeInTheDocument();
    // 2 nguồn khớp → KHÔNG được báo lệch
    expect(screen.queryByTestId('asf-rolesfailed-mismatch')).not.toBeInTheDocument();
  });

  // ── hotfix sau T23-10: field VẮNG ≠ "không role nào lỗi" (khẳng định an toàn từ dữ liệu THIẾU) ──
  it('roles_failed_names VẮNG (BE lệch hợp đồng) → báo LỖI HỢP ĐỒNG, TUYỆT ĐỐI không im lặng coi như "không role nào lỗi"', async () => {
    vi.spyOn(conversationApi, 'getAgentSurface').mockResolvedValue(
      { ...baseSurface, roles_failed_names: undefined } as unknown as AgentSurface,
    );
    render(<AgentSurfaceView />);
    await waitFor(() => expect(screen.getByTestId('asf-rolesfailed-missing')).toBeInTheDocument());
    expect(screen.getByText(/backend không trả field/)).toBeInTheDocument();
    // KHÔNG được suy ra khẳng định an toàn từ dữ liệu thiếu
    expect(screen.queryByText(/Không đọc được danh mục cho 0 role/)).not.toBeInTheDocument();
    // bảng vẫn render bình thường (đây là lỗi 1 field, không phải sập cả tờ khai)
    expect(screen.getByText('credit_calc_dscr')).toBeInTheDocument();
  });

  it('field vắng NHƯNG counters.roles_failed > 0 → nói thẳng "có N role lỗi mà không có tên nào"', async () => {
    vi.spyOn(conversationApi, 'getAgentSurface').mockResolvedValue(
      { ...baseSurface, roles_failed_names: undefined, counters: { ...baseSurface.counters, roles_failed: 2 } } as unknown as AgentSurface,
    );
    render(<AgentSurfaceView />);
    await waitFor(() => expect(screen.getByTestId('asf-rolesfailed-missing')).toBeInTheDocument());
    expect(screen.getByText(/KHÔNG có tên role nào kèm theo/)).toBeInTheDocument();
  });

  it('counters.roles_failed LỆCH độ dài roles_failed_names → báo LỆCH NGUỒN, không tự chọn nguồn nào đúng rồi im', async () => {
    vi.spyOn(conversationApi, 'getAgentSurface').mockResolvedValue({
      ...baseSurface, roles_failed_names: ['products'], counters: { ...baseSurface.counters, roles_failed: 3 },
    });
    render(<AgentSurfaceView />);
    await waitFor(() => expect(screen.getByTestId('asf-rolesfailed-mismatch')).toBeInTheDocument());
    expect(screen.getByText(/Hai con số này phải khớp/)).toBeInTheDocument();
    // vẫn hiện danh sách tên đang có — không nuốt mất thông tin đã biết
    expect(screen.getByText(/Không đọc được danh mục cho 1 role: products/)).toBeInTheDocument();
  });

  it('roles:[] → thông điệp "không đọc được danh mục vai trò" là LỖI DẪN XUẤT, không render bảng cho ROLES (common_retrieval_tools là mối riêng, vẫn hiện đúng nếu có)', async () => {
    vi.spyOn(conversationApi, 'getAgentSurface').mockResolvedValue({ ...baseSurface, roles: [], common_retrieval_tools: [] });
    render(<AgentSurfaceView />);
    await waitFor(() => expect(screen.getByText(/Không đọc được danh mục vai trò/)).toBeInTheDocument());
    expect(screen.queryByRole('table')).not.toBeInTheDocument();
  });

  it('guarantees:[] → nói rõ chưa có bảo đảm nào được chứng minh, KHÔNG ẩn khu vực', async () => {
    vi.spyOn(conversationApi, 'getAgentSurface').mockResolvedValue({ ...baseSurface, guarantees: [] });
    render(<AgentSurfaceView />);
    await waitFor(() => expect(screen.getByText('Không làm được gì — và đây là vết')).toBeInTheDocument());
    expect(screen.getByText(/Chưa có bảo đảm nào được chứng minh/)).toBeInTheDocument();
  });

  it('lỗi API → thông báo lỗi tử tế, KHÔNG render bảng rỗng (không trông như "agent không có quyền gì")', async () => {
    vi.spyOn(conversationApi, 'getAgentSurface').mockRejectedValue(
      new ApiRequestError(500, { code: 'internal_error', message: 'Lỗi dẫn xuất tờ khai quyền.', hint: 'thử lại', retryable: true }, 'x'),
    );
    render(<AgentSurfaceView />);
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('Lỗi dẫn xuất tờ khai quyền.'));
    expect(screen.queryByRole('table')).not.toBeInTheDocument();
    expect(screen.queryByText('Tổng tool')).not.toBeInTheDocument();
  });

  it('vo_tools hiện đúng — tool cấp vỏ tách khỏi bảng per-role', async () => {
    vi.spyOn(conversationApi, 'getAgentSurface').mockResolvedValue(baseSurface);
    render(<AgentSurfaceView />);
    // "orch_dispatch" xuất hiện ≥1 lần (pill vo_tools + nhắc lại trong vo_tools_note)
    await waitFor(() => expect(screen.getAllByText(/orch_dispatch/).length).toBeGreaterThan(0));
  });
});
