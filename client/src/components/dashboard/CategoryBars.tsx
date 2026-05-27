import { Badge } from '@/components/ui/Badge';
import { getCategoryIcon, formatCurrency } from '@/lib/utils';
import type { BudgetDetail } from '@/types/dashboard';

interface CategoryBarsProps {
  categories: BudgetDetail[];
}

function statusToBadge(status: string): 'ok' | 'warning' | 'over' {
  if (status === 'over' || status === 'over_budget') return 'over';
  if (status === 'warning' || status === 'near_limit') return 'warning';
  return 'ok';
}

function statusColor(status: string): string {
  const badge = statusToBadge(status);
  if (badge === 'over') return 'bg-danger';
  if (badge === 'warning') return 'bg-warning';
  return 'bg-success';
}

export function CategoryBars({ categories }: CategoryBarsProps) {
  if (!categories || categories.length === 0) {
    return <p className="text-tertiary text-xs text-center py-4">No budget data</p>;
  }

  // Sort: categories with spending first (highest → lowest), then alphabetical for $0
  const sorted = [...categories].sort((a, b) => {
    if (a.spent !== b.spent) return b.spent - a.spent;
    return a.category.localeCompare(b.category);
  });

  return (
    <div className="space-y-3">
      {sorted.map((cat) => {
        const pct = cat.budget > 0 ? Math.min((cat.spent / cat.budget) * 100, 100) : 0;
        const badgeStatus = statusToBadge(cat.status);
        const barColor = statusColor(cat.status);

        return (
          <div key={cat.category} className="space-y-1.5">
            {/* Row: icon + name, amounts, badge */}
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <span className="text-sm">{getCategoryIcon(cat.category)}</span>
                <span className="text-accent text-sm capitalize">{cat.category}</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="font-mono text-xs text-secondary">
                  {formatCurrency(cat.spent)} / {formatCurrency(cat.budget)}
                </span>
                <Badge status={badgeStatus}>{cat.status}</Badge>
              </div>
            </div>

            {/* Progress bar */}
            <div className="h-1 bg-border rounded-full overflow-hidden">
              <div
                className={`h-full rounded-full transition-all duration-500 ${barColor}`}
                style={{ width: `${pct}%` }}
              />
            </div>
          </div>
        );
      })}
    </div>
  );
}
