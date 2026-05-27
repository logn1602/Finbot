import type { APIResponse } from '../types/api';
import type {
  ChatResponse,
  STTResponse,
  TTSResponse,
  ConverseResponse,
} from '../types/chat';
import type {
  ExpenseDetail,
  ExpenseListResponse,
  CategorySummary,
  BudgetDetail,
  BudgetOverview,
  CurrentDashboard,
  HistoricalDashboard,
  CategoryDrilldown,
} from '../types/dashboard';

class ApiClient {
  private baseUrl: string;
  private accessToken: string | null = null;

  constructor() {
    this.baseUrl =
      typeof window !== 'undefined' ? window.location.origin : '';
  }

  setAccessToken(token: string): void {
    this.accessToken = token;
  }

  private getHeaders(): Record<string, string> {
    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
      'X-Timezone': Intl.DateTimeFormat().resolvedOptions().timeZone,
    };
    if (this.accessToken) {
      headers['Authorization'] = `Bearer ${this.accessToken}`;
    }
    return headers;
  }

  private async request<T>(
    method: string,
    path: string,
    body?: unknown,
  ): Promise<T> {
    const res = await fetch(`${this.baseUrl}${path}`, {
      method,
      headers: this.getHeaders(),
      body: body ? JSON.stringify(body) : undefined,
    });

    if (!res.ok) {
      const errorBody = await res.json().catch(() => null);
      throw new Error(
        errorBody?.error ?? errorBody?.detail ?? `Request failed: ${res.status}`,
      );
    }

    const json: APIResponse<T> = await res.json();
    if (!json.success) {
      throw new Error(json.error ?? 'Unknown API error');
    }
    return json.data as T;
  }

  private async requestRaw<T>(
    method: string,
    path: string,
    body?: FormData,
  ): Promise<T> {
    const headers: Record<string, string> = {
      'X-Timezone': Intl.DateTimeFormat().resolvedOptions().timeZone,
    };
    if (this.accessToken) {
      headers['Authorization'] = `Bearer ${this.accessToken}`;
    }

    const res = await fetch(`${this.baseUrl}${path}`, {
      method,
      headers,
      body,
    });

    if (!res.ok) {
      const errorBody = await res.json().catch(() => null);
      throw new Error(
        errorBody?.error ?? errorBody?.detail ?? `Request failed: ${res.status}`,
      );
    }

    const json: APIResponse<T> = await res.json();
    if (!json.success) {
      throw new Error(json.error ?? 'Unknown API error');
    }
    return json.data as T;
  }

  // ── Chat ──────────────────────────────────────────────────────────

  async chat(message: string, language?: string): Promise<ChatResponse> {
    return this.request<ChatResponse>('POST', '/api/v1/chat', {
      message,
      language,
    });
  }

  // ── Expenses ──────────────────────────────────────────────────────

  async addExpense(
    amount: number,
    category: string,
    description?: string,
  ): Promise<ExpenseDetail> {
    return this.request<ExpenseDetail>('POST', '/api/v1/expenses', {
      amount,
      category,
      description,
    });
  }

  async listExpenses(): Promise<ExpenseListResponse> {
    return this.request<ExpenseListResponse>('GET', '/api/v1/expenses');
  }

  async getTodayExpenses(): Promise<ExpenseListResponse> {
    return this.request<ExpenseListResponse>('GET', '/api/v1/expenses/today');
  }

  async getMonthlyTotal(): Promise<number> {
    return this.request<number>('GET', '/api/v1/expenses/monthly-total');
  }

  async getByCategory(): Promise<CategorySummary[]> {
    return this.request<CategorySummary[]>('GET', '/api/v1/expenses/by-category');
  }

  async undoLastExpense(): Promise<ExpenseDetail> {
    return this.request<ExpenseDetail>('DELETE', '/api/v1/expenses/last');
  }

  // ── Budgets ───────────────────────────────────────────────────────

  async setBudget(category: string, limit: number): Promise<BudgetDetail> {
    return this.request<BudgetDetail>('PUT', '/api/v1/budgets', {
      category,
      limit,
    });
  }

  async getBudgets(): Promise<BudgetOverview> {
    return this.request<BudgetOverview>('GET', '/api/v1/budgets');
  }

  async getBudgetStatus(): Promise<BudgetDetail[]> {
    return this.request<BudgetDetail[]>('GET', '/api/v1/budgets/status');
  }

  // ── Voice ─────────────────────────────────────────────────────────

  async transcribe(audioBlob: Blob): Promise<STTResponse> {
    const form = new FormData();
    form.append('file', audioBlob, 'audio.webm');
    return this.requestRaw<STTResponse>('POST', '/api/v1/voice/transcribe', form);
  }

  async synthesize(text: string, language: string): Promise<TTSResponse> {
    return this.request<TTSResponse>('POST', '/api/v1/voice/synthesize', {
      text,
      language,
    });
  }

  async converse(audioBlob: Blob): Promise<ConverseResponse> {
    const form = new FormData();
    form.append('file', audioBlob, 'audio.webm');
    return this.requestRaw<ConverseResponse>(
      'POST',
      '/api/v1/voice/converse',
      form,
    );
  }

  // ── Dashboard ─────────────────────────────────────────────────────

  async getCurrentDashboard(): Promise<CurrentDashboard> {
    return this.request<CurrentDashboard>('GET', '/api/v1/dashboard/current');
  }

  async getHistoricalDashboard(months?: number): Promise<HistoricalDashboard> {
    const query = months != null ? `?months=${months}` : '';
    return this.request<HistoricalDashboard>(
      'GET',
      `/api/v1/dashboard/historical${query}`,
    );
  }

  async getCategoryDrilldown(
    category: string,
    months?: number,
  ): Promise<CategoryDrilldown> {
    const query = months != null ? `?months=${months}` : '';
    return this.request<CategoryDrilldown>(
      'GET',
      `/api/v1/dashboard/category/${encodeURIComponent(category)}${query}`,
    );
  }

  // ── User / Health ─────────────────────────────────────────────────

  async getMe(): Promise<Record<string, any>> {
    return this.request<Record<string, any>>('GET', '/api/v1/me');
  }

  async healthCheck(): Promise<Record<string, any>> {
    return this.request<Record<string, any>>('GET', '/health');
  }
}

export const apiClient = new ApiClient();
export { ApiClient };
