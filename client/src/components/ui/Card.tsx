import { type ReactNode } from 'react';
import { cn } from '@/lib/utils';

interface CardProps {
  accent?: boolean;
  className?: string;
  children: ReactNode;
}

export function Card({ accent = false, className, children }: CardProps) {
  return (
    <div
      className={cn(
        'bg-surface border border-border rounded-2xl p-5 relative overflow-hidden',
        className,
      )}
    >
      {accent && (
        <div className="absolute top-0 inset-x-0 h-0.5 bg-gradient-to-r from-accent to-transparent" />
      )}
      {children}
    </div>
  );
}
