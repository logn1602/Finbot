'use client';

import { useCallback } from 'react';
import { apiClient } from '@/lib/api-client';
import type { ExpenseDetail, ExpenseListResponse } from '@/types/dashboard';

export function useExpenses() {
  const undoLast = useCallback(async (): Promise<ExpenseDetail | null> => {
    try {
      return await apiClient.undoLastExpense();
    } catch {
      return null;
    }
  }, []);

  const listExpenses = useCallback(async (): Promise<ExpenseListResponse> => {
    return apiClient.listExpenses();
  }, []);

  const getTodayExpenses = useCallback(async (): Promise<ExpenseListResponse> => {
    return apiClient.getTodayExpenses();
  }, []);

  return { undoLast, listExpenses, getTodayExpenses };
}
