import { cn } from '@/lib/utils';

type SpinnerSize = 'sm' | 'md' | 'lg';

interface SpinnerProps {
  size?: SpinnerSize;
  className?: string;
}

const SIZE_MAP: Record<SpinnerSize, { cls: string; px: number }> = {
  sm: { cls: 'w-4 h-4', px: 16 },
  md: { cls: 'w-6 h-6', px: 24 },
  lg: { cls: 'w-8 h-8', px: 32 },
};

export function Spinner({ size = 'md', className }: SpinnerProps) {
  const { cls, px } = SIZE_MAP[size];

  return (
    <svg
      className={cn('animate-spin text-accent', cls, className)}
      width={px}
      height={px}
      viewBox="0 0 24 24"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
    >
      <circle
        cx="12"
        cy="12"
        r="10"
        stroke="currentColor"
        strokeWidth="3"
        opacity={0.15}
      />
      <path
        d="M12 2a10 10 0 0 1 10 10"
        stroke="currentColor"
        strokeWidth="3"
        strokeLinecap="round"
      />
    </svg>
  );
}
