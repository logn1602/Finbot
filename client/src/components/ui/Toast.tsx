'use client';

import { cn } from '@/lib/utils';

type ToastType = 'success' | 'error' | 'info';

interface ToastProps {
  message: string;
  type: ToastType;
  onClose: () => void;
}

const BAR_CLASSES: Record<ToastType, string> = {
  success: 'bg-success',
  error: 'bg-danger',
  info: 'bg-accent',
};

export function Toast({ message, type, onClose }: ToastProps) {
  return (
    <div
      className={cn(
        'animate-fade-in flex items-center gap-3 bg-surface border border-border-strong rounded-xl px-4 py-3 shadow-lg relative overflow-hidden',
      )}
    >
      {/* Left color bar */}
      <div
        className={cn(
          'absolute left-0 inset-y-0 w-1 rounded-l-xl',
          BAR_CLASSES[type],
        )}
      />

      <p className="text-primary text-sm pl-2 flex-1">{message}</p>

      <button
        onClick={onClose}
        className="text-tertiary hover:text-primary transition-colors shrink-0"
        aria-label="Close"
      >
        <svg
          className="w-4 h-4"
          fill="none"
          viewBox="0 0 24 24"
          strokeWidth={2}
          stroke="currentColor"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            d="M6 18 18 6M6 6l12 12"
          />
        </svg>
      </button>
    </div>
  );
}
