// ActivityBubble.tsx — FIX-2 (sếp): chat SỐNG khi đội đang làm việc. Bubble giả-assistant ở CUỐI
// messages, chỉ hiện khi conv running. Text = sự kiện MỚI NHẤT (tái dùng latestActivityText —
// không copy logic). spinner + chữ mờ, không chiếm chỗ như message thật. Turn xong → caller ẩn.
import { latestActivityText } from '../lib/lobbyBubbles';
import type { Persona } from '../glossary';
import type { OrchTask, TraceItem } from '../types';
import './ActivityBubble.css';

export function ActivityBubble({ tasks, trace, taskRole, persona = 'bank' }: {
  tasks: OrchTask[];
  trace: TraceItem[];
  taskRole: (taskId: string) => string | undefined;
  persona?: Persona; // S30 T30-1: khách → nhãn Việt, không tên tool thô. Mặc định 'bank' = như cũ.
}) {
  const text = latestActivityText(tasks, trace, taskRole, persona);
  return (
    <div className="activity-bubble" data-testid="activity-bubble" role="status" aria-live="polite">
      <span className="deg-spinner activity-bubble__spin" aria-hidden="true" />
      {/* FIX-2 (sếp): 1 dòng ticker — event MỚI THAY TẠI CHỖ. key={text} → text đổi = remount span →
          chuyển cảnh nhẹ (fade+slide 120ms). Không xếp chồng, không nhiều dòng. */}
      <span key={text} className="activity-bubble__text">{text}</span>
    </div>
  );
}
