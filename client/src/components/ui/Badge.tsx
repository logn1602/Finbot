import { cn } from '@/lib/utils';

type BadgeStatus = 'ok' | 'warning' | 'over';

interface BadgeProps {
  status: BadgeStatus;
  children: React.ReactNode;
}

const STATUS_CLASSES: Record<BadgeStatus, string> = {
  ok: 'bg-success/15 text-success',
  warning: 'bg-warning/15 text-warning',
  over: 'bg-danger/15 text-danger',
};

export function Badge({ status, children }: BadgeProps) {
  return (
    <span
      className={cn(
        'text-[0.6rem] uppercase tracking-wide font-sans px-2 py-0.5 rounded-full',
        STATUS_CLASSES[status],
      )}
    >
      {children}
    </span>
  );
}
