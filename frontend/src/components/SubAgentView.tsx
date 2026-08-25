// SubAgentView.tsx — F2a (D-43 MUST): click sub → view FULL của sub thay vùng canvas.
// header (role+status+title) · brief (input) · trace timeline (audit persist + live SSE thinking/toolcall
// theo task_id) · result · nút Huỷ (khi running) · quay lại. Sub one-shot → KHÔNG chat 2 chiều (F2b sau).
// Look-and-feel tham khảo design/workspace/chat.jsx SubAgentView (D-13).
import { useEffect, useState } from 'react';
import { conversationApi } from '../api';
import { ApiRequestError } from '../api/client';
import { roleLabel } from '../roles';
import { customerToolText, type Persona } from '../glossary';
import { TaskMetricsChips } from './stats/TaskMetricsChips';
import { TokenBreakdownBar } from './stats/TokenBreakdownBar';
import { hasTaskMetrics, taskBreakdown } from './stats/traceMetrics';
import type { AuditRow, OrchTask, TraceItem } from '../types';
import './SubAgentView.css';

const STATUS_META: Record<string, { label: string; cls: string }> = {
  queued: { label: '● Hàng đợi', cls: 'sav__status--run' },
  running: { label: '● Đang làm việc…', cls: 'sav__status--run' },
  done: { label: '✓ Hoàn tất — đã bàn giao Main', cls: 'sav__status--done' },
  failed: { label: '✗ Đã huỷ / lỗi', cls: 'sav__status--fail' },
};

// gộp audit rows (persist) + live trace (SSE theo task_id) → 1 danh sách dòng, dedup toolcall theo id.
function mergeTrace(audit: AuditRow[], live: TraceItem[]): TraceItem[] {
  const out: TraceItem[] = audit.map((a) => ({ kind: 'tool', id: a.id, task_id: a.task_id, tool: a.tool, summary: summarizeInput(a.input) }));
  const seen = new Set(out.filter((o) => o.kind === 'tool').map((o) => o.id));
  for (const item of live) {
    if (item.kind === 'tool' && seen.has(item.id)) continue; // đã có từ audit
    out.push(item);
  }
  return out;
}

function summarizeInput(input: Record<string, unknown> | null | undefined): string {
  if (!input) return '';
  try {
    return JSON.stringify(input).slice(0, 120);
  } catch {
    return '';
  }
}

function taskResult(task: OrchTask): string | null {
  const r = task.result;
  if (!r) return null;
  if (typeof r.reason === 'string') return r.reason;
  try {
    return JSON.stringify(r, null, 2);
  } catch {
    return null;
  }
}

interface Props {
  task: OrchTask;
  liveTrace: TraceItem[]; // trace items live (SSE) đã filter theo task_id ở Workspace
  convId: string;
  onBack: () => void;
  // S28 T28-7 (mở rộng có chủ đích so với dispatch — đã khai trong báo cáo): khách BẤM ĐƯỢC vào
  // hàng việc ở bảng việc/lobby → mở đúng màn này, và ở đây cũng có 💰/🔢 y hệt khối đã bị ẩn ở
  // tab Công việc. Ẩn chỗ kia mà để lộ chỗ này thì việc ẩn chỉ là nửa vời. Mặc định true.
  showOpsTelemetry?: boolean;
  /**
   * S30 T30-1 (team-lead nâng khỏi ranh-nhỏ): màn này khách BẤM ĐƯỢC từ bảng việc/lobby, mà nó phơi
   * tên tool thô + JSON tham số + JSON kết quả — cùng họ rò rỉ với TraceBlock. Cửa khách áp ĐÚNG
   * khuôn TraceBlock: nhãn Việt qua `customerToolText`, chưa có nhãn → ẩn dòng (fail-closed).
   * 'bank' = admin/RM giữ nguyên TUYỆT ĐỐI (họ cần tên tool thật + tham số để làm việc).
   */
  persona?: Persona;
}

// Câu duy nhất cho cửa khách khi mọi bước bị ẩn. Team-lead cấp NGUYÊN VĂN — không sửa tại chỗ.
// Luôn đúng bất kể việc đang chạy hay đã xong, và không hứa gì ngoài cơ chế; kết quả nghiệp vụ
// khách xem ở card/bảng việc vốn có. (Câu cũ "sub không ghi trace" là lời khai NỘI BỘ, và với
// khách đang bị lọc thì nó còn SAI SỰ THẬT.)
const CUSTOMER_EMPTY = 'Chi tiết các bước xử lý nội bộ không hiển thị với tài khoản khách hàng.';

export function SubAgentView({ task, liveTrace, convId, onBack, showOpsTelemetry = true, persona = 'bank' }: Props) {
  const isCustomer = persona === 'customer';
  const [audit, setAudit] = useState<AuditRow[]>([]);
  const [cancelling, setCancelling] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // trace persist: GET /api/audit?task_id (sub done vẫn xem được — audit không mất).
  useEffect(() => {
    let alive = true;
    conversationApi
      .auditByTask(task.id)
      .then((rows) => { if (alive) setAudit(rows); })
      .catch(() => { /* audit lỗi không chí mạng — live trace vẫn hiển thị */ });
    return () => { alive = false; };
  }, [task.id]);

  const meta = STATUS_META[task.status] ?? STATUS_META.queued;
  const allTrace = mergeTrace(audit, liveTrace);
  // Cửa khách, fail-closed y khuôn TraceBlock: bỏ 🧠 thinking + kind lạ, và trong số tool chỉ giữ
  // tool ĐÃ CÓ nhãn Việt duyệt. Chưa có nhãn → ẩn cả dòng (không rơi về tên hàm nội bộ).
  const trace = isCustomer
    ? allTrace.filter((t) => t.kind === 'tool' && customerToolText(t.tool) !== null)
    : allTrace;
  const result = taskResult(task);
  // `taskResult` trả `result.reason` khi nó là CHUỖI, ngược lại trả JSON.stringify cả object.
  // Cửa khách chỉ được xem nhánh chuỗi đó — kiểm lại tại đây theo KIỂU, không đoán qua nội dung.
  const reasonOnly = typeof task.result?.reason === 'string';
  const running = task.status === 'running' || task.status === 'queued';

  const cancel = () => {
    if (cancelling) return;
    setCancelling(true);
    setError(null);
    conversationApi
      .interruptTask(convId, task.id)
      .catch((err: unknown) => {
        if (err instanceof ApiRequestError && err.status === 409) setError('Sub không còn chạy — có thể đã hoàn tất.');
        else setError('Huỷ sub thất bại.');
      })
      .finally(() => setCancelling(false));
  };

  return (
    <section className="sav" data-testid="subagent-view">
      <div className="sav__head">
        <button type="button" className="sav__back" onClick={onBack} aria-label="Quay lại">←</button>
        <div className="sav__head-main">
          <div className="sav__title">SUB {roleLabel(task.role)}</div>
          <div className={`sav__status ${meta.cls}`}>{meta.label}</div>
        </div>
        {running && (
          <button type="button" className="btn btn--danger sav__cancel" onClick={cancel} disabled={cancelling} data-testid="sub-cancel">
            {cancelling ? 'Đang huỷ…' : '✕ Huỷ sub'}
          </button>
        )}
      </div>

      <div className="sav__body" data-scroll>
        <div className="sav__section">
          <div className="sav__label">NHIỆM VỤ</div>
          <div className="sav__brief">{task.title}</div>
          {/* JSON tham số thô (`{"customer_id":"C001"}`) — chuỗi nội bộ, ẩn ở cửa khách. */}
          {!isCustomer && task.input && <pre className="sav__input">{summarizeInput(task.input)}</pre>}
          {/* T16-4: chip metrics per task (model·duration·cost·token) — null → không hiện (backward).
              T28-7: cửa khách ẩn hẳn. */}
          {showOpsTelemetry && <TaskMetricsChips task={task} />}
        </div>

        {/* T16-4: token breakdown per task (TÁI DÙNG component chung) — chỉ khi task CÓ metrics */}
        {showOpsTelemetry && hasTaskMetrics(task) && (
          <div className="sav__section">
            <div className="sav__label">TOKEN CỦA SUB NÀY</div>
            <TokenBreakdownBar breakdown={taskBreakdown(task)} />
          </div>
        )}

        {error && <div className="sav__error" role="alert">{error}</div>}

        <div className="sav__section">
          <div className="sav__label">DIỄN TIẾN ({trace.length})</div>
          {trace.length === 0 ? (
            <div className="sav__empty">
              {isCustomer ? CUSTOMER_EMPTY : `Chưa có hoạt động — sub ${running ? 'đang khởi động' : 'không ghi trace'}.`}
            </div>
          ) : (
            <div className="sav__trace">
              {trace.map((it, i) => (
                <div key={`${it.id}-${i}`} className={`sav__row sav__row--${it.kind}`}>
                  <span className="sav__row-icon" aria-hidden="true">{it.kind === 'thinking' ? '🧠' : '🔧'}</span>
                  {it.kind === 'thinking' ? (
                    <span className="sav__row-text">{it.text}</span>
                  ) : isCustomer ? (
                    // khách: nhãn Việt thuần (đã lọc ở trên nên không null), KHÔNG tên thô,
                    // KHÔNG `summary` (summary là tham số thô của lời gọi).
                    <span className="sav__row-tool-vi">{customerToolText(it.tool)}</span>
                  ) : (
                    <>
                      <code className="sav__row-tool">{it.tool}</code>
                      {it.summary && <span className="sav__row-text">{it.summary}</span>}
                    </>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>

        {/* KẾT QUẢ: cửa ngân hàng xem trọn (kể cả JSON). Cửa khách CHỈ xem câu lý do người-đọc-được
            (`result.reason` — chuỗi này vốn đã hiện cho khách ở bảng việc Workspace); JSON kết quả
            là dữ liệu nội bộ → ẩn. `reasonOnly` phân biệt bằng KIỂU DỮ LIỆU, không đoán theo nội dung. */}
        {result && (!isCustomer || reasonOnly) && (
          <div className="sav__section">
            <div className="sav__label">KẾT QUẢ</div>
            {isCustomer ? <div className="sav__result-vi">{result}</div> : <pre className="sav__result">{result}</pre>}
          </div>
        )}
      </div>
    </section>
  );
}
