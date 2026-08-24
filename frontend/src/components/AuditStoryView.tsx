// AuditStoryView.tsx — S23 T23-9: "Audit câu chuyện" — thanh tra/hậu kiểm gõ mã hồ sơ/biên nhận,
// xem lại TOÀN BỘ chuỗi sự kiện dẫn tới một quyết định (ai mở ca, chuyên gia nào chạy tool gì,
// ai duyệt phiếu, biên nhận nào được phát), kèm `gaps` — những gì KHÔNG có bằng chứng trong sổ.
// Data: GET /api/audit/story/{application_id|receipt_code} (BE T23-8, admin auth).
// SHAPE ĐÃ ĐỐI CHIẾU response THẬT (curl admin session :8888, 24/8, case RC-2026-100004/APP08) —
// KHÔNG chép theo mô tả dispatch (dispatch mô tả subject như nhiều field máy-đọc; response thật
// chỉ có 1 câu văn `text` đã ghép sẵn phía BE + refs — FE render nguyên câu, không tự bịa/tách).
// Case thật có 1 step ts=null (bước "Căn cứ thẩm định" là một quan sát "không tìm thấy", không
// phải sự kiện có mốc thời gian) — PHẢI hiện placeholder rõ, không format ra rỗng/"Invalid Date".
//
// Persona: thanh tra/hậu kiểm, KHÔNG phải dev — câu văn tiếng Việt là mặt chính; JSON thô chỉ ở
// nút phụ "Xem JSON gốc" (ẩn mặc định, data-testid audit-story-raw-toggle/-raw-json).
// gaps là FEATURE trung thực (dispatch: "đừng giấu xuống cuối") — đặt NGAY SAU subject, TRƯỚC
// timeline, cùng mức ưu tiên hiển thị với GuaranteesBlock của AgentSurfaceView.tsx (T23-1a).
// refs[] hiện nhỏ, click-to-copy (kind:id) — bằng chứng dẫn nguồn phải lấy được nguyên văn, không
// chỉ đọc bằng mắt rồi gõ lại tay (dễ sai).
import { useState } from 'react';
import { conversationApi } from '../api';
import { ApiRequestError } from '../api/client';
import type { AuditStory, AuditStoryRef, AuditStoryStep } from '../types';
import './AuditStoryView.css';

type LoadState = 'idle' | 'loading' | 'error' | 'ok';

export function AuditStoryView() {
  const [query, setQuery] = useState('');
  const [state, setState] = useState<LoadState>('idle');
  const [data, setData] = useState<AuditStory | null>(null);
  const [errMsg, setErrMsg] = useState('');
  const [errHint, setErrHint] = useState('');
  const [showRaw, setShowRaw] = useState(false);

  const run = () => {
    const key = query.trim();
    if (!key || state === 'loading') return;
    setState('loading');
    setData(null);
    setShowRaw(false);
    conversationApi
      .getAuditStory(key)
      .then((d) => { setData(d); setState('ok'); })
      .catch((e: unknown) => {
        const msg = e instanceof ApiRequestError ? e.body?.message : null;
        const hint = e instanceof ApiRequestError ? e.body?.hint : null;
        setErrMsg(msg || 'Không tra được câu chuyện hồ sơ — thử lại. (Lỗi TẢI DỮ LIỆU, không phải "hồ sơ không tồn tại".)');
        setErrHint(hint || '');
        setState('error');
      });
  };

  return (
    <div className="ct__section asy">
      <div className="ct__section-title">🔎 Audit câu chuyện — kể lại một hồ sơ/biên nhận</div>
      <div className="asy__meta">Nhập mã hồ sơ (vd APP08) hoặc mã biên nhận (vd RC-2026-100004) — xem lại toàn bộ chuỗi sự kiện, kèm những gì CHƯA có bằng chứng.</div>

      <div className="asy__search">
        <input
          className="ct__filter asy__input"
          placeholder="Mã hồ sơ hoặc mã biên nhận…"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyDown={(e) => { if (e.key === 'Enter') run(); }}
          aria-label="Mã hồ sơ hoặc mã biên nhận"
          data-testid="audit-story-input"
        />
        <button
          type="button"
          className="btn btn--primary asy__btn"
          onClick={run}
          disabled={!query.trim() || state === 'loading'}
          data-testid="audit-story-search"
        >
          {state === 'loading' ? 'Đang tra…' : '🔎 Tra cứu'}
        </button>
      </div>

      {state === 'idle' && <div className="ct__empty">Chưa tra cứu — nhập mã ở trên rồi bấm Tra cứu (hoặc Enter).</div>}

      {state === 'error' && (
        <div className="ct__error" role="alert">
          {errMsg}
          {errHint && <div className="asy__hint">{errHint}</div>}
        </div>
      )}

      {state === 'ok' && data && (
        data.found === false ? (
          // defensive: found=false trên HTTP 200 chưa từng thấy ở BE thật (thực tế dùng 404), nhưng
          // hợp đồng khai field này — xử đúng nếu BE sau này đổi cách báo "không thấy".
          <div className="ct__error" role="alert">Không tìm thấy hồ sơ hoặc biên nhận với mã &quot;{data.key || query.trim()}&quot;.</div>
        ) : (
          <StoryBody data={data} showRaw={showRaw} onToggleRaw={() => setShowRaw((v) => !v)} />
        )
      )}
    </div>
  );
}

function StoryBody({ data, showRaw, onToggleRaw }: { data: AuditStory; showRaw: boolean; onToggleRaw: () => void }) {
  return (
    <div className="asy__body">
      <div className="asy__subject">
        <div className="asy__subject-head">
          <span className="asy__subject-tag">Hồ sơ {data.subject.application_id}</span>
          <span className="asy__subject-tag asy__subject-tag--owner">Khách {data.subject.owner_id}</span>
        </div>
        <p className="asy__subject-text">{data.subject.text}</p>
        <RefsRow refs={data.subject.refs} />
      </div>

      <GapsBlock gaps={data.gaps} />

      <StepsTimeline steps={data.steps} />

      <button type="button" className="asy__raw-toggle" onClick={onToggleRaw} data-testid="audit-story-raw-toggle">
        {showRaw ? '▲ Ẩn JSON gốc' : '▼ Xem JSON gốc (dành cho kỹ thuật)'}
      </button>
      {showRaw && <pre className="asy__raw-json" data-testid="audit-story-raw-json">{JSON.stringify(data, null, 2)}</pre>}
    </div>
  );
}

// gaps: FEATURE trung thực, không phải chỗ xấu hổ cần giấu. rỗng ≠ ẩn khối — vẫn hiện, đổi tông
// sang xác nhận tích cực (cùng nguyên tắc guarantees:[] của AgentSurfaceView).
function GapsBlock({ gaps }: { gaps: string[] }) {
  const clean = gaps.length === 0;
  return (
    <div className={`asy__gaps ${clean ? 'asy__gaps--clean' : 'asy__gaps--warn'}`} role={clean ? undefined : 'alert'} data-testid="audit-story-gaps">
      <div className="asy__gaps-title">{clean ? '✓ Không phát hiện khoảng trống nào' : `⚠ ${gaps.length} khoảng trống — thiếu bằng chứng trong sổ`}</div>
      {clean ? (
        <div className="asy__gaps-clean-text">Mọi bước trong câu chuyện này đều có bằng chứng dẫn nguồn — không có mục nào bị bỏ trống.</div>
      ) : (
        <ul className="asy__gaps-list">
          {gaps.map((g, i) => <li key={i} className="asy__gaps-item">{g}</li>)}
        </ul>
      )}
    </div>
  );
}

function StepsTimeline({ steps }: { steps: AuditStoryStep[] }) {
  if (steps.length === 0) {
    return <div className="ct__empty" data-testid="audit-story-steps-empty">Không có bước nào được ghi nhận trong câu chuyện này.</div>;
  }
  return (
    <div className="asy__timeline">
      <div className="asy__timeline-title">Trình tự sự kiện ({steps.length} bước)</div>
      <ol className="asy__timeline-list">
        {steps.map((s, i) => (
          <li key={i} className="asy__step" data-testid={`audit-story-step-${i}`}>
            {/* ts=null → placeholder DÀI hơn mốc thời gian thật (19 ký tự mono vừa khít cột) →
                cho phép xuống dòng riêng cho nhánh này, tránh tràn đè lên tiêu đề bước. */}
            <div className={`asy__step-ts${s.ts ? '' : ' asy__step-ts--none'}`}>{fmtTs(s.ts)}</div>
            <div className="asy__step-body">
              <div className="asy__step-title">{s.title}</div>
              <div className="asy__step-text">{s.text}</div>
              <RefsRow refs={s.refs} />
            </div>
          </li>
        ))}
      </ol>
    </div>
  );
}

function RefsRow({ refs }: { refs: AuditStoryRef[] }) {
  if (refs.length === 0) return null;
  return (
    <div className="asy__refs">
      {refs.map((r, i) => <RefChip key={i} r={r} />)}
    </div>
  );
}

// click-to-copy `kind:id` — bằng chứng dẫn nguồn phải lấy nguyên văn được, không chỉ đọc-rồi-gõ-lại.
function RefChip({ r }: { r: AuditStoryRef }) {
  const [copied, setCopied] = useState(false);
  const full = `${r.kind}:${r.id}`;
  const onClick = () => {
    copyToClipboard(full).then((ok) => {
      if (ok) {
        setCopied(true);
        setTimeout(() => setCopied(false), 1200);
      }
    });
  };
  return (
    <button type="button" className="asy__ref" onClick={onClick} title={`Bấm để copy — ${full}`} data-testid="audit-story-ref">
      {copied ? '✓ đã copy' : `⛬ ${r.kind}:${shortId(r.id)}`}
    </button>
  );
}

// defensive: một số môi trường (jsdom test, trình duyệt cũ, tab không phải HTTPS/localhost) không
// có navigator.clipboard — KHÔNG throw, chỉ trả false (RefChip im lặng không đổi label "đã copy").
function copyToClipboard(text: string): Promise<boolean> {
  try {
    const c = typeof navigator !== 'undefined' ? navigator.clipboard : undefined;
    if (c?.writeText) {
      return c.writeText(text).then(() => true).catch(() => false);
    }
  } catch {
    // no-op — môi trường không hỗ trợ clipboard API
  }
  return Promise.resolve(false);
}

function shortId(id: string): string {
  return id.length > 12 ? `${id.slice(0, 8)}…` : id;
}

// ts CÓ THỂ null (case thật — xem comment đầu file) — PHẢI hiện placeholder rõ, không phải rỗng
// im lặng trông như lỗi format. ts KHÔNG đồng nhất separator (space vs 'T') nhưng luôn 19 ký tự
// đầu dạng "YYYY-MM-DD?HH:MM:SS" — slice+replace đủ, khớp convention fmtTs của ControlTower.tsx/
// AgentSurfaceView.tsx (không tự new Date() — tránh lệch timezone hiển thị so với 2 màn kia).
function fmtTs(ts: string | null): string {
  if (!ts) return '(không có mốc thời gian)';
  return ts.slice(0, 19).replace('T', ' ');
}
