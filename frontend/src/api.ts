const API_BASE_URL = "/api";

export const SESSION_EXPIRED_EVENT =
  "trading-journal:session-expired";

// Authentication interfaces

export interface UserAccount {
  id: number;
  username: string;
  email: string;
  created_at: string;
}

export interface RegisterInput {
  username: string;
  email: string;
  password: string;
}

export interface LoginInput {
  username: string;
  password: string;
}

// HTTP error class

export class ApiError extends Error {

  readonly status: number;

  constructor(message: string, status: number) {

    super(message);

    this.name = "ApiError";

    this.status = status;
  }
}

// Analytics interfaces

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

// Trade interfaces

export interface TradeJournalDetails {
  strategy: string | null;
  timeframe: string | null;
  trading_session: string | null;
  setup_tags: string[];
  plan_followed: "yes" | "no" | "partial" | null;
  notes: string | null;
}

export interface TradeInput extends Partial<TradeJournalDetails> {
  symbol: string;
  direction: "buy" | "sell";
  entry: number;
  stop_loss: number;
  take_profit: number;
  quantity: number;
  exit_price: number;
}

export interface Trade
  extends Omit<TradeInput, keyof TradeJournalDetails>,
    TradeJournalDetails {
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

// Position size calculator request

export interface PositionSizeInput {
  account_balance: number;
  risk_percentage: number;
  entry: number;
  stop_loss: number;
  take_profit: number;
  direction: "buy" | "sell";
}

// Position size calculator response

export interface PositionSizeResult
  extends PositionSizeInput {

  risk_amount: number;

  stop_distance: number;

  target_distance: number;

  position_size: number;

  position_value: number;

  risk_reward: number;

  potential_profit: number;

  potential_loss: number;
}

// Trade export request

export interface TradeExportInput {
  trade_ids: number[];
}

// Shared HTTP request function

async function requestAPI(
  endpoint: string,
  options: RequestInit = {}
): Promise<Response> {

  const headers = new Headers(options.headers);

  const method = (
    options.method || "GET"
  ).toUpperCase();

  if (options.body) {

    headers.set(
      "Content-Type",
      "application/json"
    );
  }

  if (!headers.has("Accept")) {

    headers.set(
      "Accept",
      "application/json"
    );
  }

  // CSRF protection for modifying requests

  if (
    !["GET", "HEAD", "OPTIONS"].includes(method)
  ) {

    headers.set(
      "X-CSRF-Protection",
      "1"
    );
  }

  const response = await fetch(
    `${API_BASE_URL}${endpoint}`,
    {
      ...options,
      headers,
      credentials: "same-origin",
      cache: "no-store",
      redirect: "error",
    }
  );

  if (!response.ok) {

    const errorData = await response
      .json()
      .catch(() => null);

    let message =
      `API request failed: ${response.status}`;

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

    // Detect expiration of protected sessions

    if (
      response.status === 401 &&
      (
        endpoint === "/trades" ||
        endpoint.startsWith("/trades/") ||
        endpoint.startsWith("/analytics/")
      )
    ) {

      window.dispatchEvent(
        new Event(SESSION_EXPIRED_EVENT)
      );
    }

    throw new ApiError(
      message,
      response.status
    );
  }

  return response;
}

// Shared JSON request function

async function fetchAPI<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {

  const response = await requestAPI(
    endpoint,
    options
  );

  return response.json() as Promise<T>;
}

// Register a new account

export function registerUser(
  data: RegisterInput
): Promise<UserAccount> {

  return fetchAPI<UserAccount>(
    "/auth/register",
    {
      method: "POST",
      body: JSON.stringify(data),
    }
  );
}

// Login

export function loginUser(
  data: LoginInput
): Promise<UserAccount> {

  return fetchAPI<UserAccount>(
    "/auth/login",
    {
      method: "POST",
      body: JSON.stringify(data),
    }
  );
}

// Retrieve authenticated account

export function getCurrentUser(): Promise<UserAccount> {

  return fetchAPI<UserAccount>(
    "/auth/me"
  );
}

// Logout

export async function logoutUser(): Promise<void> {

  await requestAPI(
    "/auth/logout",
    {
      method: "POST",
    }
  );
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

  return fetchAPI<Trade[]>(
    "/trades"
  );
}

export function getTrade(
  tradeId: number
): Promise<Trade> {

  return fetchAPI<Trade>(
    `/trades/${tradeId}`
  );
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

// Position size calculator endpoint

export function calculatePositionSize(
  data: PositionSizeInput
): Promise<PositionSizeResult> {

  return fetchAPI<PositionSizeResult>(
    "/calculator/position-size",
    {
      method: "POST",
      body: JSON.stringify(data),
    }
  );
}

// Browser file download helper

function downloadFile(
  blob: Blob,
  filename: string
): void {

  const url = URL.createObjectURL(blob);

  const link = document.createElement("a");

  link.href = url;

  link.download = filename;

  link.style.display = "none";

  document.body.appendChild(link);

  try {

    link.click();

  } finally {

    link.remove();

    window.setTimeout(() => {

      URL.revokeObjectURL(url);

    }, 30000);
  }
}

// Export all or selected trades

export async function downloadTradesCSV(
  tradeIds?: number[]
): Promise<void> {

  const isFiltered = tradeIds !== undefined;

  const options: RequestInit = {
    method: isFiltered ? "POST" : "GET",

    headers: {
      Accept: "text/csv",
    },
  };

  if (isFiltered) {

    const payload: TradeExportInput = {
      trade_ids: tradeIds,
    };

    options.body = JSON.stringify(payload);
  }

  const response = await requestAPI(
    "/trades/export",
    options
  );

  const contentType =
    response.headers.get("Content-Type") || "";

  if (
    !contentType.toLowerCase().startsWith("text/csv")
  ) {

    throw new Error(
      "The server returned an invalid CSV response."
    );
  }

  const blob = await response.blob();

  const filename = isFiltered
    ? "filtered_trades_export.csv"
    : "trades_export.csv";

  downloadFile(
    blob,
    filename
  );
}


// Revoke all sessions for the current account

export async function logoutAllDevices(): Promise<void> {

  await requestAPI(
    "/auth/logout-all",
    {
      method: "POST",
    }
  );
}