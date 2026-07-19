// SuggestedChips.test.tsx — CHIP-1: click chip → onPick(chuỗi) · role→bộ đúng · disabled không click.
import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { SuggestedChips } from './SuggestedChips';
import { SUGGESTED_QUESTIONS, questionsForRole } from '../lib/suggestedQuestions';

describe('questionsForRole', () => {
  it('admin → bộ admin; customer/user → bộ customer', () => {
    expect(questionsForRole('admin')).toBe(SUGGESTED_QUESTIONS.admin);
    expect(questionsForRole('customer')).toBe(SUGGESTED_QUESTIONS.customer);
    expect(questionsForRole('user')).toBe(SUGGESTED_QUESTIONS.customer); // fail-safe
  });
});

describe('SuggestedChips', () => {
  it('render 4 chip theo role customer', () => {
    render(<SuggestedChips role="customer" onPick={vi.fn()} />);
    const chips = screen.getAllByTestId('suggested-chip');
    expect(chips).toHaveLength(4);
    expect(chips[0]).toHaveTextContent(SUGGESTED_QUESTIONS.customer[0]);
  });

  it('role admin → bộ admin', () => {
    render(<SuggestedChips role="admin" onPick={vi.fn()} />);
    expect(screen.getByText(SUGGESTED_QUESTIONS.admin[0])).toBeInTheDocument();
  });

  it('click chip → onPick(CHUỖI câu đó) — gửi ngay', () => {
    const onPick = vi.fn();
    render(<SuggestedChips role="customer" onPick={onPick} />);
    fireEvent.click(screen.getAllByTestId('suggested-chip')[1]);
    expect(onPick).toHaveBeenCalledWith(SUGGESTED_QUESTIONS.customer[1]);
  });

  it('disabled (busy) → chip disabled, click KHÔNG gọi onPick (chống double-send)', () => {
    const onPick = vi.fn();
    render(<SuggestedChips role="customer" onPick={onPick} disabled />);
    const chip = screen.getAllByTestId('suggested-chip')[0];
    expect(chip).toBeDisabled();
    fireEvent.click(chip);
    expect(onPick).not.toHaveBeenCalled();
  });
});
