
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

export interface TradeInput {
  symbol: string;
  direction: "buy" | "sell";
  entry: number;
  stop_loss: number;
  take_profit: number;
  quantity: number;
  exit_price: number;
}

export interface Trade extends TradeInput {
  id: number;
  profit_loss: number;
  risk_reward: number;
  created_at: string;
}

export interface TradeMutationResponse {
  message: string;
  trade_id?: number;
  symbol?: string;
  direction?: "buy" | "sell";
  profit_loss?: number;
  risk_reward?: number;
}

async function fetchAPI<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const headers = new Headers(options.headers);

  if (options.body) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(
    `${API_BASE_URL}${endpoint}`,
    {
      ...options,
      headers,
    }
  );

  if (!response.ok) {
    const errorData = await response
      .json()
      .catch(() => null);

    let message = `API request failed: ${response.status}`;

    if (typeof errorData?.detail === "string") {
      message = errorData.detail;
    } else if (Array.isArray(errorData?.detail)) {
      message = errorData.detail
        .map(
          (error: { msg?: string }) =>
            error.msg || "Validation error"
        )
        .join("; ");
    }

    throw new Error(message);
  }

  return response.json() as Promise<T>;
}

// Analytics endpoints

export function getAnalyticsSummary(): Promise<AnalyticsSummary> {
  return fetchAPI<AnalyticsSummary>(
    "/analytics/summary"
  );
}

export function getAdvancedAnalytics(): Promise<AdvancedAnalytics> {
  return fetchAPI<AdvancedAnalytics>(
    "/analytics/advanced"
  );
}

export function getEquityCurve(): Promise<EquityCurve> {
  return fetchAPI<EquityCurve>(
    "/analytics/equity-curve"
  );
}

// Trade CRUD endpoints

export function getTrades(): Promise<Trade[]> {
  return fetchAPI<Trade[]>("/trades");
}

export function getTrade(
  tradeId: number
): Promise<Trade> {
  return fetchAPI<Trade>(`/trades/${tradeId}`);
}

export function createTrade(
  trade: TradeInput
): Promise<TradeMutationResponse> {
  return fetchAPI<TradeMutationResponse>(
    "/trades",
    {
      method: "POST",
      body: JSON.stringify(trade),
    }
  );
}

export function updateTrade(
  tradeId: number,
  trade: TradeInput
): Promise<TradeMutationResponse> {
  return fetchAPI<TradeMutationResponse>(
    `/trades/${tradeId}`,
    {
      method: "PUT",
      body: JSON.stringify(trade),
    }
  );
}

export function deleteTrade(
  tradeId: number
): Promise<TradeMutationResponse> {
  return fetchAPI<TradeMutationResponse>(
    `/trades/${tradeId}`,
    {
      method: "DELETE",
    }
  );
}
