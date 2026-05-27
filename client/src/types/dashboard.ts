export interface DailyTotal {
  date: string;
  total: number;
}

export interface CategoryBreakdown {
  category: string;
  total: number;
  count: number;
}

export interface BudgetDetail {
  category: string;
  budget: number;
  spent: number;
  remaining: number;
  percentage: number;
  projected_monthly: number;
  status: string;
}

export interface BudgetOverview {
  categories: BudgetDetail[];
  total_budget: number;
  total_spent: number;
  total_remaining: number;
}

export interface CurrentDashboard {
  month_total: number;
  today_total: number;
  today_count: number;
  budget_status: BudgetDetail[];
  category_breakdown: CategoryBreakdown[];
  daily_trend: DailyTotal[];
  insights: string[];
}

export interface MonthlySummary {
  month: string;
  total: number;
  expense_count: number;
}

export interface MonthCategoryBreakdown {
  month: string;
  category: string;
  total: number;
}

export interface BudgetPerformanceRow {
  month: string;
  category: string;
  budget: number;
  spent: number;
  percentage: number;
  status: string;
}

export interface HistoricalDashboard {
  monthly_summary: MonthlySummary[];
  category_breakdown: MonthCategoryBreakdown[];
  budget_performance: BudgetPerformanceRow[];
  daily_trend: DailyTotal[];
}

export interface CategoryDrilldown {
  category: string;
  monthly_totals: MonthlySummary[];
  budget_limit: number;
}

export interface ExpenseDetail {
  id: string | null;
  amount: number;
  category: string;
  description: string;
  date: string;
  status: string | null;
}

export interface ExpenseListResponse {
  expenses: ExpenseDetail[];
  total: number;
  count: number;
}

export interface CategorySummary {
  category: string;
  total: number;
  count: number;
}

export interface ExpenseRequest {
  amount: number;
  category: string;
  description?: string;
}

export interface BudgetRequest {
  category: string;
  limit: number;
}
