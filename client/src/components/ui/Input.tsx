'use client';

import { forwardRef, type InputHTMLAttributes } from 'react';
import { cn } from '@/lib/utils';

interface InputProps extends InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  error?: string;
}

export const Input = forwardRef<HTMLInputElement, InputProps>(
  ({ label, error, className, type = 'text', ...rest }, ref) => {
    return (
      <div className="flex flex-col">
        {label && (
          <label className="uppercase text-tertiary text-[0.68rem] tracking-wider font-sans mb-1.5">
            {label}
          </label>
        )}

        <input
          ref={ref}
          type={type}
          className={cn(
            'bg-surface border border-border-strong rounded-xl px-4 py-3 text-primary font-sans placeholder:text-tertiary transition-all outline-none',
            'focus:border-accent focus:ring-2 focus:ring-accent/10',
            error && 'border-danger focus:border-danger focus:ring-danger/10',
            className,
          )}
          {...rest}
        />

        {error && (
          <p className="mt-1.5 text-danger text-xs font-sans">{error}</p>
        )}
      </div>
    );
  },
);

Input.displayName = 'Input';
