'use client';

import {
  createContext,
  useEffect,
  useState,
  type ReactNode,
} from 'react';
import type { Session, User } from '@supabase/supabase-js';
import { supabase } from '@/lib/supabase';
import { getSession } from '@/lib/auth';
import { apiClient } from '@/lib/api-client';

export interface AuthContextValue {
  user: User | null;
  session: Session | null;
  isLoading: boolean;
  isAuthenticated: boolean;
}

export const AuthContext = createContext<AuthContextValue | undefined>(
  undefined
);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [session, setSession] = useState<Session | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    // Check for an existing session on mount
    getSession().then((existingSession) => {
      setSession(existingSession);
      setUser(existingSession?.user ?? null);
      if (existingSession?.access_token) {
        apiClient.setAccessToken(existingSession.access_token);
      }
      setIsLoading(false);
    });

    // Subscribe to auth state changes (token refresh, sign-out, etc.)
    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange((_event: any, updatedSession: any) => {
      setSession(updatedSession);
      setUser(updatedSession?.user ?? null);
      apiClient.setAccessToken(updatedSession?.access_token ?? "");
    });

    return () => {
      subscription.unsubscribe();
    };
  }, []);

  const value: AuthContextValue = {
    user,
    session,
    isLoading,
    isAuthenticated: !!session,
  };

  return (
    <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
  );
}
