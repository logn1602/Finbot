'use client';

import { useDashboard } from '@/hooks/useDashboard';
import { formatCurrency } from '@/lib/utils';
import { Spinner } from '@/components/ui/Spinner';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { StatCard } from '@/components/dashboard/StatCard';
import { BudgetRing } from '@/components/dashboard/BudgetRing';
import { CategoryBars } from '@/components/dashboard/CategoryBars';
import { SparklineTrend } from '@/components/dashboard/SparklineTrend';

export default function DashboardPage() {
  const { dashboard, isLoading, error, refresh } = useDashboard();

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-[60vh]">
        <Spinner size="lg" />
      </div>
    );
  }

  if (error || !dashboard) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[60vh] gap-4 px-4">
        <p className="text-danger text-sm text-center">
          {error ?? 'Failed to load dashboard'}
        </p>
        <Button variant="secondary" size="sm" onClick={refresh}>
          Retry
        </Button>
      </div>
    );
  }

  const budgetStatus = dashboard.budget_status ?? [];
  const dailyTrend = dashboard.daily_trend ?? [];
  const insights = dashboard.insights ?? [];

  const totalBudget = budgetStatus.reduce((sum, b) => sum + b.budget, 0);
  const totalSpent = budgetStatus.reduce((sum, b) => sum + b.spent, 0);

  return (
    <div className="px-4 py-4 space-y-4 overflow-y-auto">
      {/* Stat Cards */}
      <div className="grid grid-cols-2 gap-3">
        <StatCard
          label="This Month"
          value={formatCurrency(dashboard.month_total)}
          subtitle={`${budgetStatus.length} categories`}
          accent
        />
        <StatCard
          label="Today"
          value={formatCurrency(dashboard.today_total)}
          subtitle={`${dashboard.today_count} expense${dashboard.today_count !== 1 ? 's' : ''}`}
        />
      </div>

      {/* Budget Ring */}
      <Card accent>
        <p className="uppercase text-tertiary text-[0.68rem] tracking-wider font-sans mb-3">
          Budget Usage
        </p>
        <BudgetRing totalBudget={totalBudget} totalSpent={totalSpent} />
      </Card>

      {/* Category Breakdown */}
      <Card>
        <p className="uppercase text-tertiary text-[0.68rem] tracking-wider font-sans mb-3">
          Category Breakdown
        </p>
        <CategoryBars categories={budgetStatus} />
      </Card>

      {/* 7-Day Trend */}
      <Card>
        <p className="uppercase text-tertiary text-[0.68rem] tracking-wider font-sans mb-3">
          7-Day Trend
        </p>
        <SparklineTrend data={dailyTrend} />
      </Card>

      {/* Insights */}
      {insights.length > 0 && (
        <Card>
          <p className="uppercase text-tertiary text-[0.68rem] tracking-wider font-sans mb-3">
            Insights
          </p>
          <div className="space-y-2">
            {insights.map((insight, i) => (
              <div key={i} className="border-l-2 border-l-accent pl-3 py-1">
                <p className="text-secondary text-sm">{insight}</p>
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
}
