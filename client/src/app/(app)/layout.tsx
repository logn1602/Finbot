'use client';

import { useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { useAuth } from '@/hooks/useAuth';
import { Spinner } from '@/components/ui/Spinner';
import { BottomNav } from '@/components/ui/BottomNav';

export default function AppLayout({ children }: { children: React.ReactNode }) {
  const { isAuthenticated, isLoading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!isLoading && !isAuthenticated) {
      router.replace('/login');
    }
  }, [isLoading, isAuthenticated, router]);

  if (isLoading) {
    return (
      <div className="min-h-screen bg-bg flex items-center justify-center">
        <Spinner size="lg" />
      </div>
    );
  }

  if (!isAuthenticated) {
    return null;
  }

  return (
    <div className="min-h-screen bg-bg flex flex-col">
      {/* ── Fixed top header ── */}
      <header className="sticky top-0 z-40 bg-bg/90 backdrop-blur-md border-b border-border">
        <div className="max-w-lg mx-auto flex flex-col justify-center px-4 h-14">
          <span className="font-display text-accent text-lg sm:text-xl tracking-tight select-none leading-none">
            💰 FinBot
          </span>
          <span className="text-accent/40 text-[0.55rem] sm:text-[0.6rem] font-sans tracking-wide select-none pl-7">
            Your Personal Finance Assistant
          </span>
        </div>
      </header>

      {/* ── Page content ── */}
      <main className="flex-1 max-w-lg mx-auto w-full pb-20">
        {children}
      </main>

      <BottomNav />
    </div>
  );
}
