'use client';

import { useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { useAuth } from '@/hooks/useAuth';

export default function AuthLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const { isAuthenticated, isLoading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!isLoading && isAuthenticated) {
      router.replace('/chat');
    }
  }, [isAuthenticated, isLoading, router]);

  if (isLoading) {
    return (
      <div className="flex min-h-dvh items-center justify-center bg-bg">
        <div className="h-8 w-8 animate-spin rounded-full border-2 border-accent border-t-transparent" style={{ width: 32, height: 32 }} />
      </div>
    );
  }

  if (isAuthenticated) return null;

  return (
    <div className="flex min-h-dvh flex-col items-center justify-center bg-bg px-4">
      {/* Logo */}
      <div className="mb-8 text-center">
        <h1 className="font-display text-3xl font-semibold text-accent">
          <span className="mr-2">💰</span>FinBot
        </h1>
        <p className="mt-2 text-sm text-secondary">
          Your AI-powered financial assistant
        </p>
      </div>

      {/* Card */}
      <div className="w-full max-w-md rounded-2xl border border-border bg-surface p-6">
        {children}
      </div>
    </div>
  );
}
