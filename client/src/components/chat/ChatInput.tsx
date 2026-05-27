'use client';

import { useState, type KeyboardEvent } from 'react';

interface ChatInputProps {
  onSend: (text: string) => void;
  disabled: boolean;
}

export function ChatInput({ onSend, disabled }: ChatInputProps) {
  const [text, setText] = useState('');

  const handleSend = () => {
    const trimmed = text.trim();
    if (!trimmed || disabled) return;
    onSend(trimmed);
    setText('');
  };

  const handleKeyDown = (e: KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="flex items-center gap-2">
      <input
        type="text"
        value={text}
        onChange={(e) => setText(e.target.value)}
        onKeyDown={handleKeyDown}
        placeholder="Ask FinBot anything..."
        disabled={disabled}
        className="flex-1 bg-surface border border-border-strong rounded-3xl px-5 py-3 text-primary text-sm placeholder:text-tertiary outline-none focus:border-accent transition-colors"
      />
      <button
        type="button"
        onClick={handleSend}
        disabled={!text.trim() || disabled}
        className="flex items-center justify-center w-11 h-11 rounded-full bg-accent text-on-accent disabled:opacity-40 transition-opacity shrink-0"
        aria-label="Send message"
      >
        {/* Arrow-up icon */}
        <svg
          width="18"
          height="18"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2.5"
          strokeLinecap="round"
          strokeLinejoin="round"
        >
          <line x1="12" y1="19" x2="12" y2="5" />
          <polyline points="5 12 12 5 19 12" />
        </svg>
      </button>
    </div>
  );
}
