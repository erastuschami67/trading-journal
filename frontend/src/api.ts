
const API_BASE_URL = "http://127.0.0.1:8000";

export interface AnalyticsSummary {
  total_trades: number;
  winning_trades: number;
  losing_trades: number;
  breakeven_trades: number;
  win_rate: number;
  gross_profit: number;
  gross_loss: number;
  net_profit: number;
  average_win: number;
  average_loss: number;
  profit_factor: number | null;
  expectancy: number;
}

export interface AdvancedAnalytics {
  equity_curve: number[];
  max_drawdown: number;
  longest_winning_streak: number;
  longest_losing_streak: number;
}

export interface EquityCurve {
  equity_curve: number[];
}

async function fetchAPI<T>(endpoint: string): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${endpoint}`);

  if (!response.ok) {
    throw new Error(`API request failed: ${response.status}`);
  }

  return response.json() as Promise<T>;
}

export function getAnalyticsSummary(): Promise<AnalyticsSummary> {
  return fetchAPI<AnalyticsSummary>("/analytics/summary");
}

export function getAdvancedAnalytics(): Promise<AdvancedAnalytics> {
  return fetchAPI<AdvancedAnalytics>("/analytics/advanced");
}

export function getEquityCurve(): Promise<EquityCurve> {
  return fetchAPI<EquityCurve>("/analytics/equity-curve");
}
export interface Trade {
  id: number;
  symbol: string;
  direction: "buy" | "sell";
  entry: number;
  stop_loss: number;
  take_profit: number;
  quantity: number;
  exit_price: number;
  profit_loss: number;
  risk_reward: number;
  created_at: string;
}

export function getTrades(): Promise<Trade[]> {
  return fetchAPI<Trade[]>("/trades");
}
