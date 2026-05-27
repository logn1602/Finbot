'use client';

import { SUGGESTION_CHIPS } from '@/lib/constants';

interface SuggestionChipsProps {
  onSelect: (text: string) => void;
}

export function SuggestionChips({ onSelect }: SuggestionChipsProps) {
  return (
    <div className="flex overflow-x-auto scrollbar-hide gap-2 pb-2 px-4">
      {SUGGESTION_CHIPS.map((chip) => (
        <button
          key={chip.label}
          type="button"
          onClick={() => onSelect(chip.label)}
          className="bg-surface-2 border border-border-strong rounded-full px-4 py-2 text-secondary text-xs whitespace-nowrap hover:border-accent hover:text-accent transition-colors shrink-0"
        >
          {chip.icon} {chip.label}
        </button>
      ))}
    </div>
  );
}
