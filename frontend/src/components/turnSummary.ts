// turnSummary.ts — UX-3 (19/7): summary turn đã xong cho TraceBlock ("✓ N việc · roles · thời gian").
// Pure → test data-in→out (tách khỏi component: fast-refresh sạch + test trực tiếp). wall-clock =
// thời gian user THẬT chờ (max ended − min started); thiếu timestamp → null (KHÔNG bịa NaN).
import type { OrchTask } from '../types';
import { roleLabel } from '../roles';

export interface TurnSummary { count: number; roles: string[]; durationMs: number | null }

export function summarizeTurn(tasks: OrchTask[]): TurnSummary {
  const list = Array.isArray(tasks) ? tasks : [];
  const roles: string[] = [];
  for (const t of list) { const r = roleLabel(t.role); if (r && !roles.includes(r)) roles.push(r); }
  const starts = list.map((t) => t.started_at).filter((x): x is string => !!x);
  const ends = list.map((t) => t.ended_at).filter((x): x is string => !!x);
  let durationMs: number | null = null;
  if (starts.length && ends.length) {
    const min = starts.reduce((a, b) => (a < b ? a : b));
    const max = ends.reduce((a, b) => (a > b ? a : b));
    const ms = new Date(max).getTime() - new Date(min).getTime();
    durationMs = Number.isFinite(ms) && ms >= 0 ? ms : null;
  }
  return { count: list.length, roles, durationMs };
}
