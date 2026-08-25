// Canvas.tsx — panel phải: tab Đội làm việc (lobby 3D chi nhánh BANK + bảng việc) | Công việc (cards).
// Lobby 3D (D-24 ĐÓNG — thay constellation D-53, người chốt 18/7): three.js, scene tĩnh render-on-demand,
// agent 'run' → icon nhấp nháy trên đầu. Card từ SSE/full-state, render defensive. Look-and-feel: design/ (D-13).
import { useEffect, useRef, useState } from 'react';
import type { Card, Message, OrchTask, TraceItem } from '../types';
import { CardRenderer } from './cards/CardRenderer';
import type { DecideFn } from './cards/ApprovalPanel';
import type { FormSubmitFn } from './cards/FormCard';
import { TaskBadge } from './TaskBadge';
import { Lobby3D, type LobbyStatus, type HeadPositions } from './Lobby3D';
import { LobbyBubbles } from './LobbyBubbles';
import { ConvMetricsPanel } from './stats/ConvMetricsPanel';
import { CiteTrace } from './CiteTrace';
import type { Persona } from '../glossary';
import { shouldAutoSwitch, isNewCard } from './canvasAutoSwitch';
import './Canvas.css';

// 4 phòng ban sub. Main không nằm trong grid sub (là điều phối).
const SUB_ROLES = ['credit', 'legal', 'products', 'ops'] as const;

interface Props {
  cards: Card[];
  tasks: OrchTask[];
  convId?: string; // T-cite: cần cho CiteTrace tra auditByConv khi card.task_id=null (card của Main)
  persona?: Persona; // T-glossary (D-71): bank giữ thuật ngữ raw+hover; customer dịch hẳn. Default 'bank'.
  cardsEpoch?: number; // S16 UX-2 fix: bump mỗi applyFullState → phân biệt full-state-replace vs SSE-upsert
  teamWorking?: boolean; // FIX-3/chọn-lọc: turn-window cho luật max-1-switch/turn (false→true = turn mới → reset)
  messages?: Message[]; // S16 T16-4 (polish): conv-wide data cho ConvMetricsPanel (dời từ cột chat sang đây)
  trace?: TraceItem[];
  onDecide?: DecideFn;
  canDecide?: boolean; // D-56 — chỉ admin (ngân hàng) quyết phiếu; customer thấy "chờ ngân hàng"
  onFormSubmit?: FormSubmitFn; // T9-3 — khách nộp hồ sơ (card type 'form')
  formDrafts?: Record<string, Record<string, string>>; // DF-A-04 — form values sống qua đổi tab
  onFormDraftChange?: (cardId: string, values: Record<string, string>) => void;
  onSelectSub?: (taskId: string) => void; // click sub (live map/bảng việc) → mở SubAgentView (F2a)
  // S28 T28-7: cửa khách KHÔNG thấy khối "Chi phí & token cả ca" (+ Token theo loại + Tool-call
  // nhiều nhất). Mặc định true → admin/RM y nguyên. Lý do ở `surfaceVisibility.ts`.
  showOpsTelemetry?: boolean;
}

// trạng thái sub từ task mới nhất của role đó (running/done/failed) → dot màu.
function subStatus(tasks: OrchTask[], role: string): OrchTask['status'] | 'idle' {
  const t = tasks.filter((x) => x.role === role).at(-1);
  return t?.status ?? 'idle';
}

// task mới nhất của 1 role (để click nhân vật lobby → mở sub đó).
function latestTaskOfRole(tasks: OrchTask[], role: string): OrchTask | undefined {
  return tasks.filter((t) => t.role === role).at(-1);
}

export function Canvas({ cards, tasks, convId = '', persona = 'bank', cardsEpoch = 0, teamWorking = false, messages = [], trace = [], onDecide, canDecide, onFormSubmit, formDrafts, onFormDraftChange, onSelectSub, showOpsTelemetry = true }: Props) {
  const [tab, setTab] = useState<'lobby' | 'work'>('lobby');
  // citation chip bấm (T-cite, EVAL-Q02): tra ngược audit thật qua CiteTrace, KHÔNG còn banner tĩnh.
  const [cited, setCited] = useState<{ taskId: string | null; source: string } | null>(null);
  const onCite = (taskId: string | null, source: string) => setCited({ taskId, source });
  // LOBBY-1: toạ độ đầu agent (từ Lobby3D project) → overlay LobbyBubbles định vị. jsdom no-WebGL → {}.
  const [headPositions, setHeadPositions] = useState<HeadPositions>({});

  // S16 UX-2: TỰ MỞ tab "Công việc" khi card actionable MỚI (form/document/approval) đổ về SSE →
  // khách được hỏi form vẫn THẤY (không cần biết bấm tab). Grace 10s: user vừa TỰ click tab → không cướp.
  const seenActionableRef = useRef<Set<string>>(new Set()); // id card đã thấy (detect NEW không PRESENT)
  const lastManualClickRef = useRef<number>(0); // 0 = chưa từng click (first form LUÔN qua grace — hard criterion)
  const lastEpochRef = useRef<number>(-1); // epoch cards đã xử lý — phân biệt full-state replace vs SSE upsert
  const switchedThisTurnRef = useRef(false); // FREQUENCY: đã switch trong turn này chưa (max 1 lần/turn)
  const prevTeamWorkingRef = useRef(false); // theo teamWorking để phát hiện turn MỚI (false→true → reset)
  const [highlightId, setHighlightId] = useState<string | null>(null);
  const workScrollRef = useRef<HTMLDivElement | null>(null);

  // FREQUENCY: teamWorking false→true = turn MỚI → reset quyền switch (được switch 1 lần cho turn này).
  useEffect(() => {
    if (teamWorking && !prevTeamWorkingRef.current) switchedThisTurnRef.current = false;
    prevTeamWorkingRef.current = teamWorking;
  }, [teamWorking]);

  // UX-2 FIX (tester epoch): effect chạy cả khi cards HOẶC cardsEpoch đổi.
  // - cardsEpoch ĐỔI = applyFullState REPLACE (mở ca / refetch onopen / turn-done): SEED toàn bộ
  //   actionable hiện tại vào seen + reset click, KHÔNG chạy decision → mở ca cũ có form/approval
  //   KHÔNG giật. (Sửa race cũ: seed [activeId] chạy lúc cards=[] batched → rỗng → card cũ bị coi mới.)
  // - epoch KHÔNG đổi = SSE upsert (card MỚI giữa turn): chạy shouldAutoSwitch → trigger (hard criterion).
  useEffect(() => {
    if (cardsEpoch !== lastEpochRef.current) {
      // FULL-STATE REPLACE: card này là của ca vừa load (không phải "mới đổ về") → seed, không switch.
      lastEpochRef.current = cardsEpoch;
      lastManualClickRef.current = 0; // ca mới → chưa click gì (first-form-luôn-switch giữ)
      seenActionableRef.current = new Set(cards.filter(isNewCard).map((c) => c.id));
      return;
    }
    // SSE UPSERT (epoch không đổi): card id MỚI → quyết định auto-switch (type∉NON_SWITCH ∧ ≤1 lần/turn).
    const d = shouldAutoSwitch(tab, seenActionableRef.current, cards, lastManualClickRef.current, Date.now(), switchedThisTurnRef.current);
    for (const c of cards) if (isNewCard(c)) seenActionableRef.current.add(c.id);
    if (d.switchToWork) { setTab('work'); switchedThisTurnRef.current = true; } // FREQUENCY: đánh dấu đã switch
    if (d.scrollToId) {
      setHighlightId(d.scrollToId);
      requestAnimationFrame(() => {
        workScrollRef.current?.querySelector(`[data-card-id="${d.scrollToId}"]`)?.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
      });
      const t = setTimeout(() => setHighlightId(null), 1600);
      return () => clearTimeout(t);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [cards, cardsEpoch]);

  // user TỰ click tab → ghi mốc thời gian (grace period chống cướp tab)
  const manualSetTab = (t: 'lobby' | 'work') => { lastManualClickRef.current = Date.now(); setTab(t); };

  // trạng thái từng agent cho lobby 3D (map TaskStatus → trạng thái hiển thị); Main 'run' nếu có sub chạy
  const agentStatus = (role: string): LobbyStatus => {
    const st = subStatus(tasks, role);
    return st === 'running' || st === 'queued' ? 'run' : st === 'done' ? 'done' : st === 'failed' ? 'err' : 'idle';
  };
  const subStates = SUB_ROLES.map(agentStatus);
  const agents: Record<string, LobbyStatus> = {
    planner: subStates.includes('run') ? 'run' : subStates.includes('done') ? 'done' : 'idle',
    credit: agentStatus('credit'), legal: agentStatus('legal'), products: agentStatus('products'), ops: agentStatus('ops'),
  };
  const handleSelectRole = (role: string) => {
    const task = latestTaskOfRole(tasks, role);
    if (task && onSelectSub) onSelectSub(task.id);
  };

  return (
    <section className="canvas">
      <div className="canvas__tabs">
        <button
          type="button"
          className={`canvas__tab${tab === 'lobby' ? ' canvas__tab--active' : ''}`}
          onClick={() => manualSetTab('lobby')}
        >
          🏛 Đội làm việc
        </button>
        <button
          type="button"
          className={`canvas__tab${tab === 'work' ? ' canvas__tab--active' : ''}`}
          onClick={() => manualSetTab('work')}
          data-testid="canvas-tab-work"
        >
          ▦ Công việc{cards.length > 0 ? ` (${cards.length})` : ''}
        </button>
      </div>

      {tab === 'lobby' ? (
        <div className="canvas__lobby">
          {/* live map 3D — chi nhánh BANK (D-24 lobby-3D): click nhân vật → mở SubAgentView.
              LOBBY-1: wrapper relative + LobbyBubbles overlay (bong bóng thoại trên đầu agent). */}
          <div className="canvas__lobby-stage">
            <Lobby3D agents={agents} onSelect={handleSelectRole} onHeadPositions={setHeadPositions} />
            <LobbyBubbles tasks={tasks} trace={trace} positions={headPositions} persona={persona} />
          </div>

          {/* bảng việc */}
          <div className="canvas__tasks">
            <div className="canvas__tasks-label">BẢNG VIỆC</div>
            {tasks.length === 0 ? (
              <div className="canvas__tasks-empty">Chưa có việc nào được giao.</div>
            ) : (
              <div className="canvas__tasks-list">
                {tasks.map((t) => (
                  <div
                    key={t.id}
                    className={`canvas__task-row${onSelectSub ? ' canvas__task-row--clickable' : ''}`}
                    onClick={onSelectSub ? () => onSelectSub(t.id) : undefined}
                    role={onSelectSub ? 'button' : undefined}
                    tabIndex={onSelectSub ? 0 : undefined}
                    onKeyDown={onSelectSub ? (e) => e.key === 'Enter' && onSelectSub(t.id) : undefined}
                    data-testid={`task-row-${t.id}`}
                  >
                    <TaskBadge task={t} />
                    <span className="canvas__task-title">{t.title}</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      ) : (
        <div className="canvas__work" data-scroll ref={workScrollRef}>
          {cited && (
            <CiteTrace source={cited.source} taskId={cited.taskId} convId={convId} onClose={() => setCited(null)} />
          )}
          {cards.length === 0 ? (
            <div className="canvas__empty">
              ▦ Sản phẩm công việc (chỉ số · điều kiện · tờ trình…) sẽ hiện ở đây khi đội trình bày.
            </div>
          ) : (
            <div className="canvas__cards">
              {cards.map((card) => (
                // UX-2: data-card-id để scroll tới card mới; highlight 1 nhịp khi vừa auto-switch
                <div key={card.id} data-card-id={card.id} className={`canvas__card-wrap${highlightId === card.id ? ' canvas__card-wrap--flash' : ''}`}>
                  <CardRenderer card={card} onCite={onCite} onDecide={onDecide} canDecide={canDecide} persona={persona} onFormSubmit={onFormSubmit}
                    formDrafts={formDrafts} onFormDraftChange={onFormDraftChange} />
                </div>
              ))}
            </div>
          )}

          {/* S16 T16-4 (polish, user chốt): metrics TỔNG cả ca — dời khỏi cột chat sang đây (cột phải),
              CUỐI tab Công việc, dưới cards, cùng dòng cuộn → không chiếm chỗ hội thoại, không che card.
              has_any=false (ca cũ) → panel tự ẩn (backward).
              S28 T28-7: cửa khách ẩn HẲN khối này (số vận hành, không phải việc của khách). */}
          {showOpsTelemetry && <ConvMetricsPanel tasks={tasks} messages={messages} trace={trace} />}
        </div>
      )}
    </section>
  );
}
