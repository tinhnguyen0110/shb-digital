// AgentSurfaceView.tsx — S23 T23-1a-fe: bảng khai quyền admin, dẫn xuất từ GET /api/agent-surface
// (BE T23-1a). Mặt tiền của luận điểm sản phẩm: khoe "KHÔNG làm được gì — và đây là vết".
// SHAPE đã đối chiếu response THẬT (xem comment đầu types.ts) — 24/8 có 1 lần RÁP LỆCH thật: hợp
// đồng ban đầu chỉ liệt kê 2 giá trị `tables_source`, FE code đúng chữ nhưng BE sinh ≥4 giá trị →
// 2 tool nhạy nhất (`ops_disburse` có khoá, `legal_classify_profile` chạm hồ sơ công an) bị GIẤU
// SẠCH danh sách bảng dù BE đã biết. Luật rút ra (architect ghi vào plan): CHUỖI HIỂN THỊ không
// bao giờ là đầu vào luồng điều khiển — rẽ nhánh CHỈ theo field máy-đọc (`tables_known`/
// `tables_possibly_incomplete`/`access_guard`), `tables_source` giờ CHỈ để hiển thị.
// Render TUYỆT ĐỐI TRUNG THỰC với field, không tự "làm đẹp" bằng khoảng trắng:
//   - !tables_known → chữ RÕ "⚠ không xác định được" · tables_known && possibly_incomplete → hiện
//     ĐỦ bảng đã biết + badge "có thể còn thiếu" · KHÔNG còn nhánh "tables.length===0 → không chạm
//     bảng nào" (đúng lỗi ráp lệch — 0 phần tử có thể là "chưa trích được", không phải "biết chắc 0").
//   - mismatch=true / access_guard_detail có giá trị → cảnh báo NỔI BẬT (dòng riêng, không cột nhỏ).
//   - declared_read_only=null → badge "LAB không khai" (KHÔNG hiện thành read-only).
//   - roles:[] → "không đọc được danh mục vai trò"; roles_failed_names≠[] → liệt kê role NÀO lỗi
//     (khác species: 1 số role đọc được, 1 số không — không lẫn với "toàn bộ không đọc được").
//   - guarantees:[] → nói rõ chưa có bảo đảm nào được chứng minh, KHÔNG ẩn khu đó.
//   - lỗi API/timeout → thông báo lỗi tử tế, KHÔNG render bảng rỗng (hiểu lầm nguy hiểm nhất của
//     màn này: bảng an toàn trống-vì-lỗi-mạng ≠ "agent không có quyền gì").
// Ghép màn: T23-1b (nhật ký bị chặn, dispatch sau) thêm 1 section NGAY DƯỚI comment "T23-1b" cuối
// file — chỗ đã chừa, không xây trước.
import { Fragment, useEffect, useState } from 'react';
import { conversationApi } from '../api';
import { ApiRequestError } from '../api/client';
import { roleLabel } from '../roles';
import type { AgentSurface, AgentSurfaceGuarantee, AgentSurfaceTool } from '../types';
import './AgentSurfaceView.css';

export function AgentSurfaceView() {
  const [data, setData] = useState<AgentSurface | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let alive = true;
    setLoading(true);
    conversationApi
      .getAgentSurface()
      .then((d) => { if (alive) { setData(d); setError(null); } })
      .catch((e: unknown) => {
        if (!alive) return;
        const hint = e instanceof ApiRequestError ? e.body?.message : null;
        setError(hint || 'Không tải được tờ khai quyền — thử tải lại. (Đây là lỗi TẢI DỮ LIỆU, không phải "đội agent không có quyền gì".)');
      })
      .finally(() => { if (alive) setLoading(false); });
    return () => { alive = false; };
  }, []);

  if (loading) {
    return <div className="ct__section"><div className="ct__empty">Đang tải tờ khai quyền…</div></div>;
  }
  // Defensive bắt buộc: lỗi API → KHÔNG render bảng rỗng trông như "agent không có quyền gì".
  if (error || !data) {
    return (
      <div className="ct__section">
        <div className="ct__error" role="alert">{error ?? 'Không tải được tờ khai quyền.'}</div>
      </div>
    );
  }

  const rolesUnavailable = data.roles.length === 0;
  // `roles_failed_names` KHÔNG optional trong hợp đồng (types.ts) → field vắng = LỖI HỢP ĐỒNG BE,
  // KHÔNG phải "không role nào lỗi". Trước đây viết `?? []` — biến dữ liệu THIẾU thành một khẳng
  // định AN TOÀN, sai đúng về phía TRẤN AN, trên chính cái bảng dùng để khoe giới hạn quyền (cùng
  // lớp bug polarity `tables_possibly_incomplete`). Dùng Array.isArray: kiểm THẬT lúc chạy, không
  // tin khai báo type (BE lệch hợp đồng thì type nói dối).
  const rolesFailedMissing = !Array.isArray(data.roles_failed_names);
  const rolesFailed = rolesFailedMissing ? [] : data.roles_failed_names;
  // 2 nguồn ĐỘC LẬP nói cùng một sự thật (số role lỗi dẫn xuất) thì PHẢI khớp. Lệch = finding thật,
  // không phải lỗi hiển thị — và không được tự chọn nguồn nào đúng rồi im lặng: báo LỆCH.
  const rolesFailedCountMismatch = !rolesFailedMissing && rolesFailed.length !== data.counters.roles_failed;

  return (
    <div className="ct__section asf">
      <div className="ct__section-title">🔒 Bảng khai quyền — cái lồng nhìn thấy được</div>
      <div className="asf__meta">Sinh lúc {fmtTs(data.generated_at)} · mọi field dẫn xuất từ code thật, không hardcode.</div>

      <div className="ct__stat-grid">
        <Counter label="Tổng tool" value={data.counters.tools_total} />
        <Counter label="Có khoá (gated)" value={data.counters.tools_gated} />
        <Counter label="Bảng không xác định được" value={data.counters.tables_unresolved} warn={data.counters.tables_unresolved > 0} />
        <Counter label="Bảng có thể còn thiếu" value={data.counters.tables_partial} warn={data.counters.tables_partial > 0} />
        <Counter label="Lệch khai báo (mismatch)" value={data.counters.mismatches} danger={data.counters.mismatches > 0} />
        <Counter label="Role lỗi dẫn xuất" value={data.counters.roles_failed} danger={data.counters.roles_failed > 0} />
      </div>

      {/* field VẮNG ≠ "không role nào lỗi" — nói thẳng là lỗi hợp đồng, đừng suy ra khẳng định an toàn */}
      {rolesFailedMissing && (
        <div className="ct__error" role="alert" data-testid="asf-rolesfailed-missing">
          ⚠ LỖI HỢP ĐỒNG — backend không trả field <code>roles_failed_names</code>. KHÔNG kết luận được &quot;mọi role đều đọc được&quot;: có thể có role lỗi dẫn xuất mà tờ khai này không biết. Báo backend/architect.
          {data.counters.roles_failed > 0 && <> Bộ đếm đang báo <b>{data.counters.roles_failed}</b> role lỗi nhưng KHÔNG có tên role nào kèm theo.</>}
        </div>
      )}

      {/* roles_failed_names: MỘT SỐ role lỗi, khác species với rolesUnavailable (TOÀN BỘ lỗi) — báo rõ role NÀO */}
      {rolesFailed.length > 0 && (
        <div className="ct__error" role="alert">Không đọc được danh mục cho {rolesFailed.length} role: {rolesFailed.join(', ')} (lỗi dẫn xuất phía backend cho riêng role này — role khác vẫn hiện đúng bên dưới).</div>
      )}

      {/* 2 nguồn độc lập lệch nhau → báo LỆCH, không tự chọn nguồn nào đúng rồi im */}
      {rolesFailedCountMismatch && (
        <div className="ct__error" role="alert" data-testid="asf-rolesfailed-mismatch">
          ⚠ LỆCH NGUỒN — bộ đếm báo <b>{data.counters.roles_failed}</b> role lỗi dẫn xuất, nhưng danh sách tên chỉ có <b>{rolesFailed.length}</b> ({rolesFailed.length > 0 ? rolesFailed.join(', ') : 'rỗng'}). Hai con số này phải khớp — đây là finding thật, không phải lỗi hiển thị. Báo backend/architect.
        </div>
      )}

      <GuaranteesBlock guarantees={data.guarantees} legend={data.proof_kind_legend} />

      {rolesUnavailable ? (
        <div className="ct__error" role="alert">Không đọc được danh mục vai trò — khác hẳn "đội agent không có tool nào" (đây là lỗi dẫn xuất phía backend, báo architect).</div>
      ) : (
        data.roles.map((r) => <RoleToolsTable key={r.role} title={roleLabel(r.role)} tools={r.tools} />)
      )}

      {/* common_retrieval_tools: SONG SONG với roles, KHÔNG thuộc riêng role nào — không nhét vào roles.map ở trên */}
      {data.common_retrieval_tools.length > 0 && (
        <RoleToolsTable title="Tool tra cứu dùng chung (không thuộc riêng role nào)" tools={data.common_retrieval_tools} />
      )}

      {data.vo_tools.length > 0 && (
        <div className="asf__vo">
          <div className="asf__vo-title">Tool cấp vỏ (điều phối — ngoài per-role)</div>
          <div className="asf__vo-rows">
            {data.vo_tools.map((t) => (
              <span key={t.name} className="asf__vo-pill">{t.name} <i>· {t.server}</i></span>
            ))}
          </div>
          {/* vo_tools_note PHẢI hiện — giải thích giới hạn thật của tờ khai (vd purpose_resolve chưa quét được), không phải chữ trang trí */}
          {data.vo_tools_note && <div className="asf__vo-note">{data.vo_tools_note}</div>}
        </div>
      )}

      {/* T23-1b (dispatch sau): thêm section "Nhật ký bị chặn" (kèm mẫu số total/blocked) NGAY
          Ở ĐÂY, cùng tab "Bảng khai quyền" — không xây trước, chỉ chừa chỗ. */}
    </div>
  );
}

function Counter({ label, value, warn, danger }: { label: string; value: number; warn?: boolean; danger?: boolean }) {
  const cls = danger ? 'ct__stat--failed' : warn ? 'ct__stat--waiting_approval' : '';
  return (
    <div className={`ct__stat ${cls}`}>
      <div className="ct__stat-num">{value}</div>
      <div className="ct__stat-label">{label}</div>
    </div>
  );
}

// Khối 4 — mỗi guarantee có mechanism + bằng chứng. Test id PHẢI nhìn thấy được (không giấu sau
// tooltip). proof_kind='surface_scan' → PHẢI kèm mẫu số đã soi (field `scan`) — cùng nguyên tắc
// "luôn hiện mẫu số" (T23-1b), không chỉ khẳng định suông "đã quét sạch".
function GuaranteesBlock({ guarantees, legend }: { guarantees: AgentSurfaceGuarantee[]; legend: AgentSurface['proof_kind_legend'] }) {
  return (
    <div className="asf__guarantees">
      <div className="asf__guarantees-title">Không làm được gì — và đây là vết</div>
      {guarantees.length === 0 ? (
        <div className="ct__empty">Chưa có bảo đảm nào được chứng minh (khối này đang rỗng thật — không phải lỗi hiển thị).</div>
      ) : (
        <ul className="asf__guarantee-list">
          {guarantees.map((g, i) => (
            <li key={`${g.claim_vi}-${i}`} className="asf__guarantee-row">
              <div className="asf__guarantee-claim">
                ✓ {g.claim_vi}{' '}
                <span className={`pill ${g.proof_kind === 'door' ? 'pill--pass' : 'pill--main'}`} title={legend?.[g.proof_kind] ?? ''}>
                  {g.proof_kind === 'door' ? 'thử qua cửa thật' : 'quét toàn bề mặt'}
                </span>
              </div>
              <div className="asf__guarantee-mech">Cơ chế: {g.mechanism}</div>
              <div className="asf__guarantee-tests">
                Chứng minh:{' '}
                {g.proof_tests.map((t) => (
                  <code key={t} className="asf__test-id">{t}</code>
                ))}
              </div>
              {g.proof_kind === 'surface_scan' && (
                <div className="asf__scan">
                  {g.scan ? (
                    <>Mẫu số đã quét: {g.scan.scanned_functions} hàm · {g.scan.scanned_roles} role · {g.scan.unreadable} không đọc được · {g.scan.offenders.length} vi phạm{g.scan.offenders.length > 0 ? ` (${g.scan.offenders.join(', ')})` : ''}.</>
                  ) : (
                    <span role="alert">⚠ Thiếu mẫu số quét (field `scan`) — proof_kind="surface_scan" PHẢI kèm mẫu số, đây là lỗi hợp đồng, báo team-lead.</span>
                  )}
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

function RoleToolsTable({ title, tools }: { title: string; tools: AgentSurfaceTool[] }) {
  return (
    <div className="asf__role">
      <div className="asf__role-title">{title} — {tools.length} tool</div>
      {tools.length === 0 ? (
        <div className="ct__empty">Không có tool nào (trạng thái hợp lệ, không phải lỗi).</div>
      ) : (
        <table className="ct__audit asf__table">
          <thead>
            <tr><th>Tool</th><th>Mô tả</th><th>Params</th><th>Quyền</th><th>Canh bằng cơ chế</th><th>Bảng chạm</th></tr>
          </thead>
          <tbody>
            {tools.map((t) => (
              <Fragment key={t.name}>
                <tr className={t.mismatch ? 'asf__row--mismatch' : ''}>
                  <td className="asf__tool-name">{t.name}</td>
                  <td className="asf__tool-desc">{t.desc}</td>
                  <td className="asf__tool-params">{t.params.join(', ') || '—'}</td>
                  <td><PermissionBadge tool={t} /></td>
                  <td><span className={`pill ${t.access_guard === 'gated' ? 'pill--warn' : 'pill--pass'}`}>{t.access_guard === 'gated' ? '🔒 gated' : '🚪 read_scope'}</span></td>
                  <td><TablesCell tool={t} /></td>
                </tr>
                {/* mismatch: dòng cảnh báo RIÊNG bên dưới, KHÔNG nhét trong 1 ô nhỏ — finding an toàn thật phải nổi bật */}
                {t.mismatch && (
                  <tr className="asf__row--mismatch">
                    <td colSpan={6}>
                      <div className="asf__mismatch" role="alert">⚠ LỆCH KHAI BÁO — <b>{t.name}</b> khai read-only nhưng SQL thật có ghi. Đây là finding an toàn thật, không phải lỗi hiển thị.</div>
                    </td>
                  </tr>
                )}
                {/* access_guard_detail: luật phụ NGOÀI access_guard chuẩn (vd D-68 notes_search) — cùng mức ưu tiên nổi bật với mismatch */}
                {t.access_guard_detail && (
                  <tr className="asf__row--guardnote">
                    <td colSpan={6}>
                      <div className="asf__guardnote">🔎 LUẬT PHỤ — <b>{t.name}</b>: {t.access_guard_detail}</div>
                    </td>
                  </tr>
                )}
              </Fragment>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

function PermissionBadge({ tool }: { tool: AgentSurfaceTool }) {
  return (
    <div className="asf__perm">
      <span className={`pill ${tool.write ? 'pill--fail' : 'pill--pass'}`}>{tool.write ? 'CÓ GHI' : 'chỉ đọc'}</span>
      {tool.declared_read_only === null ? (
        <span className="pill pill--main" title="ANNOTATIONS không khai readOnlyHint cho tool này — không suy ra read-only">LAB không khai</span>
      ) : (
        <span className="asf__declared">khai: {tool.declared_read_only ? 'read-only' : 'có ghi'}</span>
      )}
    </div>
  );
}

// 3 nhánh MÁY ĐỌC (tables_known/tables_possibly_incomplete) — KHÔNG rẽ nhánh theo tables_source
// (chuỗi hiển thị, value space MỞ — chính lỗi ráp lệch 24/8: hợp đồng cũ chỉ liệt kê 2 giá trị,
// BE sinh ≥4, rẽ nhánh theo chuỗi giấu sạch bảng của đúng 2 dòng nhạy nhất). KHÔNG còn nhánh
// "tables.length===0 → không chạm bảng nào" — 0 phần tử có thể là "chưa trích được" không phải
// "biết chắc 0", nhánh đó đã BỊ BỎ theo đúng lệnh sau lần ráp lệch.
function TablesCell({ tool }: { tool: AgentSurfaceTool }) {
  if (!tool.tables_known) {
    return <span className="asf__tables-unresolved" title={`tables_source (chỉ hiển thị): ${tool.tables_source}`}>⚠ không xác định được</span>;
  }
  const list = tool.tables.length > 0 ? tool.tables.join(', ') : '(0 bảng)';
  if (tool.tables_possibly_incomplete) {
    return (
      <span className="asf__tables" title={`tables_source (chỉ hiển thị): ${tool.tables_source}`}>
        {list} <span className="pill pill--warn">⚠ có thể còn thiếu</span>
      </span>
    );
  }
  return <span className="asf__tables" title={`tables_source (chỉ hiển thị): ${tool.tables_source}`}>{list}</span>;
}

function fmtTs(ts: string): string {
  return ts ? ts.slice(0, 19).replace('T', ' ') : '';
}
