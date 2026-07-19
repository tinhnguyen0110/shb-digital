// SuggestedChips.tsx — CHIP-1 (demo-polish): 4 chip câu hỏi gợi ý ở ca mới. Click = GỬI NGAY
// (đi đúng đường onSend/sendChat hiện có, không đường tắt). busy → disabled (không double-send).
// Câu dài → wrap/ellipsis 2 theme. Hiện/ẩn do caller quyết (chỉ render khi ca mới chưa có message).
import { questionsForRole } from '../lib/suggestedQuestions';
import type { UserRole } from '../types';
import './SuggestedChips.css';

interface Props {
  role: UserRole;
  onPick: (question: string) => void; // = sendChat (gửi ngay như user gõ + Enter)
  disabled?: boolean; // busy/pending → không cho click (double-send)
}

export function SuggestedChips({ role, onPick, disabled }: Props) {
  const questions = questionsForRole(role);
  if (questions.length === 0) return null;

  return (
    <div className="sugchips" data-testid="suggested-chips">
      <div className="sugchips__label">Gợi ý — bấm để hỏi ngay</div>
      <div className="sugchips__row">
        {questions.map((q) => (
          <button
            key={q}
            type="button"
            className="sugchips__chip"
            onClick={() => onPick(q)}
            disabled={disabled}
            data-testid="suggested-chip"
            title={q}
          >
            {q}
          </button>
        ))}
      </div>
    </div>
  );
}
