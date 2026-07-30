import type { ForecastHistoryResponse, ForecastResponse } from "../types/stock";

export function normalizeForecast(forecast: ForecastResponse): ForecastResponse {
  return {
    ...forecast,
    sentiment_features_used: forecast.sentiment_features_used ?? false,
    context_features_used: forecast.context_features_used ?? false,
    sentiment_comparison: forecast.sentiment_comparison ?? { available: false },
    model_comparison: forecast.model_comparison ?? [],
    calibration: forecast.calibration ?? null,
    horizons: forecast.horizons ?? [],
    regime: forecast.regime ?? null,
    backtest: forecast.backtest ?? null,
    feature_importance: forecast.feature_importance ?? [],
    conformal: forecast.conformal ?? null,
    volatility_model: forecast.volatility_model ?? null,
    drift: forecast.drift ?? null,
    regime_calibration: forecast.regime_calibration ?? [],
    path_7d: forecast.path_7d ?? [],
    transfer_learning: forecast.transfer_learning ?? null,
    metrics: {
      ...forecast.metrics,
      brier_score: forecast.metrics.brier_score ?? forecast.calibration?.brier_score ?? null,
    },
  };
}

export function normalizeForecastHistory(
  history: ForecastHistoryResponse,
): ForecastHistoryResponse {
  return {
    ...history,
    data: history.data.map(normalizeForecast),
  };
}
