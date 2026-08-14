import type {
  AskReportResponse,
  BatchSyncResponse,
  ExperimentListResponse,
  FinancialReportResponse,
  ForecastHistoryResponse,
  ForecastResponse,
  HealthResponse,
  PortfolioSimResponse,
  RankResponse,
  StockListResponse,
  StockNewsResponse,
  StockSyncResponse,
} from "../types/stock";
import { normalizeForecast, normalizeForecastHistory } from "../utils/forecast";
import { authHeaders } from "./authToken";

const API_BASE_URL = (
  (import.meta.env.VITE_API_BASE_URL as string | undefined)?.trim().replace(/^\uFEFF/, "").replace(/\/$/, "")
  || "/api/v1"
);

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  const headers = {
    ...(init?.headers ?? {}),
    ...(await authHeaders()),
  };
  try {
    response = await fetch(`${API_BASE_URL}${path}`, { ...init, headers });
  } catch {
    throw new Error("Unable to reach the API. Confirm that the backend is running.");
  }
  if (!response.ok) {
    let message = `Request failed with status ${response.status}`;
    try {
      const body = (await response.json()) as { detail?: string };
      if (body.detail) message = body.detail;
    } catch {
      // Preserve the status-based fallback when the response is not JSON.
    }
    throw new Error(message);
  }
  return response.json() as Promise<T>;
}

export function loadHealth(): Promise<HealthResponse> {
  return request("/health");
}

export function synchronizeStock(symbol: string): Promise<StockSyncResponse> {
  return request(`/stocks/${encodeURIComponent(symbol)}/sync`, { method: "POST" });
}

export function synchronizeContext(): Promise<BatchSyncResponse> {
  return request("/stocks/sync-context", { method: "POST" });
}

export function loadStockData(symbol: string): Promise<StockListResponse> {
  return request(`/stocks/${encodeURIComponent(symbol)}?limit=5000&order=desc`);
}

export function trainForecast(symbol: string): Promise<ForecastResponse> {
  return request<ForecastResponse>(`/forecasts/${encodeURIComponent(symbol)}/train`, { method: "POST" }).then(
    normalizeForecast,
  );
}

export function loadForecastHistory(symbol: string): Promise<ForecastHistoryResponse> {
  return request<ForecastHistoryResponse>(`/forecasts/${encodeURIComponent(symbol)}/history?limit=5`).then(
    normalizeForecastHistory,
  );
}

export function loadFinancialReport(symbol: string): Promise<FinancialReportResponse> {
  return request(`/forecasts/${encodeURIComponent(symbol)}/report`);
}

export function askFinancialReport(symbol: string, question: string): Promise<AskReportResponse> {
  return request(`/forecasts/${encodeURIComponent(symbol)}/ask-report`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
  });
}

export function loadStockNews(symbol: string): Promise<StockNewsResponse> {
  return request(`/news/${encodeURIComponent(symbol)}?limit=10`);
}

export function rankForecasts(symbols: string[], retrain = false): Promise<RankResponse> {
  return request("/forecasts/rank", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ symbols, retrain }),
  });
}

export function simulatePortfolio(
  symbols: string[],
  transactionCostBps = 5,
): Promise<PortfolioSimResponse> {
  return request("/forecasts/portfolio", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      symbols,
      transaction_cost_bps: transactionCostBps,
      retrain: false,
    }),
  });
}

export function loadExperiments(limit = 20, symbol?: string): Promise<ExperimentListResponse> {
  const params = new URLSearchParams({ limit: String(limit) });
  if (symbol) params.set("symbol", symbol);
  return request(`/forecasts/experiments?${params.toString()}`);
}
