'use client';

import type { ChatMessage } from '@/types/chat';

interface MessageBubbleProps {
  message: ChatMessage;
}

export function MessageBubble({ message }: MessageBubbleProps) {
  const isUser = message.role === 'user';

  return (
    <div
      className={`flex ${isUser ? 'justify-end' : 'justify-start'} animate-fade-in`}
    >
      <div
        className={`flex flex-col gap-1 ${
          isUser ? 'max-w-[75%] items-end' : 'max-w-[85%]'
        }`}
      >
        <div
          className={
            isUser
              ? 'bg-accent text-on-accent rounded-[18px_4px_18px_18px] px-4 py-2.5'
              : 'bg-surface border border-border text-primary rounded-[4px_18px_18px_18px] px-4 py-2.5'
          }
        >
          <p className="font-sans text-[0.88rem] leading-relaxed whitespace-pre-wrap">
            {message.text}
          </p>
        </div>

        {message.actionTaken && (
          <span className="text-tertiary text-xs px-2">
            ✓ {message.actionTaken}
          </span>
        )}
      </div>
    </div>
  );
}
