// CiteTrace.tsx — T-cite (EVAL-Q02 finding): citation chip trên card bấm được (SPEC §6 "citation chip
// trỏ về tool-call gốc") — phần "trỏ về" trước đây CHƯA làm (CitationChip chỉ mở banner tên tool tĩnh,
// text để lại "trace tool-call đầy đủ ở Sprint 4"). Component này tra NGƯỢC audit thật (GET /api/audit,
// đã có sẵn — auditByTask/auditByConv, KHÔNG đụng BE) → hiện input/output tool-call khớp `source` để
// người đối chiếu con số trên card với bằng chứng gốc, ngay tại Workspace (không cần biết đường sang
// Control Tower — nơi đó còn 403 với persona khách, D-56).
import { useEffect, useState } from 'react';
import { conversationApi } from '../api';
import type { AuditRow } from '../types';
import './CiteTrace.css';

interface Props {
  source: string; // tên tool (vd "cust_get") — khớp AuditRow.tool
  taskId: string | null; // có → tra theo sub cụ thể; null (card của Main) → tra theo cả ca
  convId: string;
  onClose: () => void;
}

function fmtTs(ts: string): string {
  return ts ? ts.slice(0, 19).replace('T', ' ') : '';
}

// input/output là dict tự do (N3 vỏ-mù) — render JSON gọn, không parse/suy diễn field.
function fmtJson(v: Record<string, unknown> | null | undefined): string | null {
  if (v == null || Object.keys(v).length === 0) return null;
  try {
    return JSON.stringify(v, null, 2);
  } catch {
    return null;
  }
}

export function CiteTrace({ source, taskId, convId, onClose }: Props) {
  const [rows, setRows] = useState<AuditRow[] | null>(null);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    let alive = true;
    setRows(null);
    setErr(null);
    const fetcher = taskId ? conversationApi.auditByTask(taskId) : convId ? conversationApi.auditByConv(convId) : null;
    if (!fetcher) { setErr('Ca này chưa có mã — không tra được nhật ký tool.'); return; }
    fetcher
      .then((all) => { if (alive) setRows(all.filter((r) => r.tool === source)); })
      .catch(() => { if (alive) setErr('Không tra được nhật ký tool-call — có thể do quyền truy cập hoặc audit ca này chưa sẵn.'); });
    return () => { alive = false; };
  }, [source, taskId, convId]);

  return (
    <div className="cite-trace" role="status" data-testid="cite-trace">
      <div className="cite-trace__head">
        <span className="cite-trace__icon" aria-hidden="true">⛬</span>
        Nguồn: <b>{source}</b>
        <button type="button" className="cite-trace__close" onClick={onClose} aria-label="Đóng">✕</button>
      </div>
      {rows === null && err === null && <div className="cite-trace__state">Đang tra nhật ký tool-call…</div>}
      {err && <div className="cite-trace__state cite-trace__state--err">{err}</div>}
      {rows !== null && rows.length === 0 && !err && (
        <div className="cite-trace__state">Không tìm thấy lần gọi <code>{source}</code> nào trong audit ca này.</div>
      )}
      {rows !== null && rows.length > 0 && (
        <div className="cite-trace__rows">
          {rows.slice(0, 3).map((r) => {
            const input = fmtJson(r.input);
            const output = fmtJson(r.output);
            return (
              <div key={r.id} className="cite-trace__row">
                <div className="cite-trace__meta">{fmtTs(r.ts)} · actor: {r.actor}</div>
                {input && <pre className="cite-trace__json"><span className="cite-trace__label">input</span>{input}</pre>}
                {output && <pre className="cite-trace__json"><span className="cite-trace__label">output</span>{output}</pre>}
                {!input && !output && <div className="cite-trace__empty">(tool-call chưa có input/output ghi lại)</div>}
              </div>
            );
          })}
          {rows.length > 3 && <div className="cite-trace__more">+ {rows.length - 3} lần gọi khác trong ca — xem đủ ở Control Tower › Nhật ký tool.</div>}
        </div>
      )}
    </div>
  );
}
