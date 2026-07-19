// TraceBlock.tsx — khối trace trong chat (F1 · D-43 user track). Gom thinking + toolcall → dòng trace.
// UX-3 (19/7): turn ĐANG CHẠY → auto-EXPAND (sân khấu demo, hiện live full + spinner UX-1); turn XONG
// → collapse thành 1 dòng summary "✓ N việc · roles · thời gian" (click expand xem lại). Lịch sử conv
// cũ load (running=false) → collapsed default (hết rác lịch sử). Defensive N3: thinking dài line-clamp.
import { useEffect, useState } from 'react';
import type { OrchTask, TraceItem } from '../types';
import { roleLabel } from '../roles';
import { fmtDuration } from './stats/traceMetrics';
import { summarizeTurn } from './turnSummary';
import { McpToolName } from './McpBadge';
import './TraceBlock.css';

// task_id → tên actor. main (task_id null) = điều phối; task_id khác → role của task đó (nếu biết).
function actorLabel(taskId: string | null, taskRole?: string): string {
  if (taskId == null) return 'Main';
  return taskRole ? roleLabel(taskRole) : 'Sub';
}

interface Props {
  items: TraceItem[];
  // map task_id → role (từ tasks) để hiện tên actor đúng; optional.
  taskRole?: (taskId: string) => string | undefined;
  running?: boolean; // UX-3: turn đang chạy → auto-expand; xong → collapse summary. undefined → collapsed.
  tasks?: OrchTask[]; // UX-3: nguồn summary (N việc · roles · thời gian)
  hideReasoning?: boolean; // P2c: role customer → ẩn 🧠 reasoning + luật nội bộ (chỉ thấy tool-call + kết quả)
}

export function TraceBlock({ items: rawItems, taskRole, running, tasks = [], hideReasoning }: Props) {
  const [open, setOpen] = useState(!!running);
  // UX-3: open BÁM cạnh running (chỉ khi running ĐỔI GIÁ TRỊ — không re-fire mỗi trace append; user
  // toggle tay giữa các cạnh vẫn giữ). running→true: expand (live); →false: collapse summary.
  // mount conv cũ (running=false) → collapsed = "lịch sử collapsed default" miễn phí.
  useEffect(() => { setOpen(!!running); }, [running]);

  // P2c: khách (customer) KHÔNG thấy reasoning nội bộ. Fail-closed — chỉ giữ kind='tool' (tool-call
  // + kết quả rõ ràng); thinking/kind lạ → coi reasoning → ẩn. admin giữ full (hideReasoning=false).
  const items = hideReasoning ? rawItems.filter((i) => i.kind === 'tool') : rawItems;

  if (items.length === 0) return null; // không trace → không hiện khối rỗng (defensive)

  const nTool = items.filter((i) => i.kind === 'tool').length;
  const nThink = items.filter((i) => i.kind === 'thinking').length;
  // summary hiện khi turn XONG (collapsed + không còn running): "✓ N việc · roles · thời gian".
  const sum = summarizeTurn(tasks);
  const showSummary = !running && !open && sum.count > 0;

  return (
    <div className="trace" data-testid="trace-block">
      <button
        type="button"
        className="trace__toggle"
        onClick={() => setOpen((o) => !o)}
        aria-expanded={open}
      >
        <span className={`trace__caret${open ? ' trace__caret--open' : ''}`}>▸</span>
        <span className="trace__label">
          {showSummary ? (
            <>
              <span className="trace__done" data-testid="trace-summary">✓ {sum.count} việc</span>
              {sum.roles.length > 0 && <span className="trace__count"> · {sum.roles.join(' · ')}</span>}
              {sum.durationMs != null && <span className="trace__count"> · {fmtDuration(sum.durationMs)}</span>}
            </>
          ) : (
            <>
              Diễn tiến đội — {items.length} bước
              {nTool > 0 && <span className="trace__count"> · 🔧 {nTool}</span>}
              {nThink > 0 && <span className="trace__count"> · 🧠 {nThink}</span>}
            </>
          )}
        </span>
      </button>

      {open && (
        <div className="trace__body">
          {items.map((it, i) => {
            const actor = actorLabel(it.task_id, it.task_id ? taskRole?.(it.task_id) : undefined);
            // key = id + index: toolcall id unique (dedup); thinking id có thể trùng ts → index bảo unique.
            const key = `${it.id}-${i}`;
            if (it.kind === 'thinking') {
              return (
                <div key={key} className="trace__row trace__row--think">
                  <span className="trace__icon" aria-hidden="true">🧠</span>
                  <span className="trace__actor">{actor}</span>
                  <span className="trace__text trace__text--clamp">{it.text}</span>
                </div>
              );
            }
            return (
              <div key={key} className="trace__row trace__row--tool">
                <span className="trace__icon" aria-hidden="true">🔧</span>
                <span className="trace__actor">{actor}</span>
                <McpToolName tool={it.tool} className="trace__tool" />
                {it.summary && <span className="trace__text trace__text--clamp">{it.summary}</span>}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
