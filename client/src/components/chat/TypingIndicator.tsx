'use client';

export function TypingIndicator() {
  return (
    <div className="flex justify-start">
      <div className="bg-surface border border-border rounded-[4px_18px_18px_18px] px-4 py-3 flex items-center gap-1.5">
        <span
          className="w-2 h-2 rounded-full bg-tertiary animate-typing-dot"
          style={{ animationDelay: '0ms' }}
        />
        <span
          className="w-2 h-2 rounded-full bg-tertiary animate-typing-dot"
          style={{ animationDelay: '200ms' }}
        />
        <span
          className="w-2 h-2 rounded-full bg-tertiary animate-typing-dot"
          style={{ animationDelay: '400ms' }}
        />
      </div>
    </div>
  );
}
