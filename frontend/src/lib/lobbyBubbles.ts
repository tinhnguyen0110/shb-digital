// lobbyBubbles.ts — LOBBY-1 (demo-polish): chọn text bong bóng thoại per role từ (tasks, trace).
// PURE → test data-in→out (jsdom không đo three.js). "Event mới nhất thắng" theo ARRAY-ORDER + status
// (trace append-ordered, task có status terminal) — KHÔNG đọc timestamp (trace không mang ts → không NaN;
// fade do render-stamp key={text} ở component). Text cắt ≤40 ký tự + ellipsis.
import type { OrchTask, TraceItem } from '../types';
import { roleLabel } from '../roles';
import { customerToolText, type Persona } from '../glossary';

const MAX_LEN = 40;
function clip(s: string): string {
  const t = (s ?? '').trim();
  return t.length > MAX_LEN ? t.slice(0, MAX_LEN - 1) + '…' : t;
}

// SUB role → text bubble. Ưu tiên: terminal status (done/failed) > tool-call cuối > title (queued/started).
function subText(task: OrchTask, trace: TraceItem[], persona: Persona): string {
  if (task.status === 'done') return '✓ Xong — bàn giao MAIN';
  if (task.status === 'failed') return '⚠ Gặp lỗi';
  // running/queued → tool-call MỚI NHẤT của task này (array-order: cuối = mới nhất)
  const lastTool = [...trace].reverse().find((t) => t.kind === 'tool' && t.task_id === task.id && t.tool);
  if (lastTool && lastTool.kind === 'tool') {
    // S30 T30-1: bong bóng này nổi trên đầu agent ở tab "Đội làm việc" — KHÁCH XEM ĐƯỢC. Nhãn Việt
    // cho khách; chưa có nhãn → rơi về title việc (đã là tiếng Việt) chứ KHÔNG hiện tên tool thô.
    if (persona === 'customer') {
      const vi = customerToolText(lastTool.tool);
      return clip(vi ? `⚙ ${vi}` : `📋 ${task.title || 'Đang xử lý'}`);
    }
    return clip(`⚙ ${lastTool.tool}`);
  }
  return clip(`📋 ${task.title || 'Đang xử lý'}`);
}

// MAIN (planner): orch_dispatch cuối (task_id=null) → "📨 Giao việc: <role>". Parse role từ summary
// nếu sạch (role=credit); không thì "📨 Điều phối". KHÔNG có dispatch → không bubble.
function mainText(trace: TraceItem[]): string | null {
  const dispatch = [...trace].reverse().find((t) => t.kind === 'tool' && t.task_id == null && t.tool === 'orch_dispatch');
  if (!dispatch || dispatch.kind !== 'tool') return null;
  const m = /role\s*=\s*([a-z_]+)/i.exec(dispatch.summary ?? '');
  if (m) return clip(`📨 Giao việc: ${roleLabel(m[1])}`);
  return '📨 Điều phối';
}

// FIX-2: activity bubble trong CHAT — 1 text SỰ KIỆN MỚI NHẤT toàn cục (tái dùng logic newest-event).
// Ưu tiên: tool-call mới nhất "<Role> · ⚙ <tool>" > task đang chạy "<Role> · đang <việc>" > "Đội đang
// xử lý…". taskRole map trace.task_id → role hiển thị. Defensive: rỗng → fallback, không NaN.
export function latestActivityText(
  tasks: OrchTask[],
  trace: TraceItem[],
  taskRole: (taskId: string) => string | undefined,
  // S30 T30-1: cửa khách KHÔNG được thấy tên tool thô ở dòng ticker này. Mặc định 'bank' = như cũ.
  persona: Persona = 'bank',
): string {
  const tr = Array.isArray(trace) ? trace : [];
  const ts = Array.isArray(tasks) ? tasks : [];
  // task_id → RoleLabel (null = MAIN → 'Điều phối'). taskRole lookup từ tasks; không có → 'Đội'.
  const label = (taskId: string | null): string => {
    if (taskId == null) return 'Điều phối';
    const r = taskRole(taskId);
    return r ? roleLabel(r) : 'Đội';
  };

  // Contract map chuẩn (ưu tiên trên→dưới):
  // 1) toolcall mới nhất → "<Role> · ⚙ <tool>" (MAIN+SUB, task_id null = Điều phối)
  const lastTool = [...tr].reverse().find((t) => t.kind === 'tool' && t.tool);
  if (lastTool && lastTool.kind === 'tool') {
    // Cửa khách: nhãn Việt đã duyệt; tool CHƯA có nhãn → KHÔNG rơi về tên thô mà dùng câu chung
    // `đang xử lý…` (chuỗi đã có sẵn ở nhánh 3 dưới — không chế câu mới cho mặt khách).
    // Bắt được lúc verify T30-1 trên hệ thật: dòng này hiện `Pháp chế · ⚙ present` cho KHÁCH, mà nó
    // nằm trên đường MẶC ĐỊNH (không cần bấm mở gì) — hở hơn cả chỗ tester bắt.
    if (persona === 'customer') {
      return clip(`${label(lastTool.task_id)} · ${customerToolText(lastTool.tool) ?? 'đang xử lý…'}`);
    }
    return clip(`${label(lastTool.task_id)} · ⚙ ${lastTool.tool}`);
  }

  // 2) chưa toolcall nhưng CÓ thinking → "<Role> · đang phân tích…" — CHỈ dùng SỰ TỒN TẠI event,
  //    KHÔNG render text (giữ P2c: khách không thấy nội dung reasoning).
  const lastThink = [...tr].reverse().find((t) => t.kind === 'thinking');
  if (lastThink) return clip(`${label(lastThink.task_id)} · đang phân tích…`);

  // 3) chỉ mới task.created (chưa toolcall/thinking) → theo status:
  //    queued (đã nhận, chưa started) → "<Role> · đã nhận việc…" · running → "<Role> · <title>"
  const pending = [...ts].reverse().find((t) => t.status === 'running' || t.status === 'queued');
  if (pending) {
    if (pending.status === 'queued' && pending.started_at == null) return clip(`${roleLabel(pending.role)} · đã nhận việc…`);
    return clip(`${roleLabel(pending.role)} · ${pending.title || 'đang xử lý'}`);
  }

  // 4) chỉ conversation.status=running → fallback
  return 'Đội đang xử lý…';
}

// Trả { role: text } — role có event mới → text; role không có → vắng key (component gate no-bubble).
// mỗi role lấy TASK MỚI NHẤT của role đó (array-order cuối) để quyết text.
export function computeBubbles(tasks: OrchTask[], trace: TraceItem[], persona: Persona = 'bank'): Record<string, string> {
  const out: Record<string, string> = {};
  const ts = Array.isArray(tasks) ? tasks : [];
  const tr = Array.isArray(trace) ? trace : [];

  // SUB: mỗi role → task mới nhất của role đó
  const latestByRole = new Map<string, OrchTask>();
  for (const t of ts) if (t.role) latestByRole.set(t.role, t); // ghi đè → cuối = mới nhất
  for (const [role, task] of latestByRole) out[role] = subText(task, tr, persona);

  // MAIN (planner)
  const mt = mainText(tr);
  if (mt) out.planner = mt;

  return out;
}
