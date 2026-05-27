'use client';

import { useState, useEffect, useCallback } from 'react';
import { apiClient } from '@/lib/api-client';
import type { BudgetOverview } from '@/types/dashboard';

export function useBudgets() {
  const [budgets, setBudgets] = useState<BudgetOverview | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchBudgets = useCallback(async () => {
    try {
      setIsLoading(true);
      setError(null);
      const data = await apiClient.getBudgets();
      setBudgets(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load budgets');
    } finally {
      setIsLoading(false);
    }
  }, []);

  const refresh = useCallback(() => {
    fetchBudgets();
  }, [fetchBudgets]);

  const updateBudget = useCallback(
    async (category: string, limit: number) => {
      await apiClient.setBudget(category, limit);
      await fetchBudgets();
    },
    [fetchBudgets],
  );

  // Fetch on mount
  useEffect(() => {
    fetchBudgets();
  }, [fetchBudgets]);

  return { budgets, isLoading, error, updateBudget, refresh };
}
