// LobbyBubbles.tsx — LOBBY-1: bong bóng thoại HTML nổi trên đầu từng agent 3D. Text từ computeBubbles
// (tasks/trace). Vị trí % từ Lobby3D.onHeadPositions. Fade do RENDER-STAMP (key={text} → text đổi =
// remount → CSS animation 5s forwards restart → ẩn); KHÔNG đọc event-ts (trace không mang ts → không NaN).
// Gate: chỉ render bubble khi CÓ position cho role đó (jsdom no-WebGL → no position → no bubble → App.test sạch).
import { computeBubbles } from '../lib/lobbyBubbles';
import type { HeadPositions } from './Lobby3D';
import type { Persona } from '../glossary';
import type { OrchTask, TraceItem } from '../types';
import './LobbyBubbles.css';

export function LobbyBubbles({ tasks, trace, positions, persona = 'bank' }: { tasks: OrchTask[]; trace: TraceItem[]; positions: HeadPositions; persona?: Persona }) {
  const bubbles = computeBubbles(tasks, trace, persona);
  const roles = Object.keys(bubbles).filter((role) => positions[role]); // gate: có position mới render

  if (roles.length === 0) return null;

  return (
    <div className="lobbybub" data-testid="lobby-bubbles" aria-hidden="true">
      {roles.map((role) => {
        const p = positions[role];
        const text = bubbles[role];
        return (
          <div
            key={`${role}:${text}`} /* text đổi → remount → fade restart (render-stamp, không timer JS) */
            className="lobbybub__item"
            style={{ left: `${p.xPct}%`, top: `${p.yPct}%` }}
            data-testid={`lobby-bubble-${role}`}
          >
            <span className="lobbybub__text">{text}</span>
            <span className="lobbybub__tail" aria-hidden="true" />
          </div>
        );
      })}
    </div>
  );
}
