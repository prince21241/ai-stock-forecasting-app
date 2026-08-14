export interface HealthResponse {
  status: "healthy" | "degraded" | "unavailable";
  application: "healthy" | "unavailable";
  database: "healthy" | "unavailable";
  redis: "healthy" | "unavailable";
}

export interface StockPrice {
  trading_date: string;
  open_price: string;
  high_price: string;
  low_price: string;
  close_price: string;
  volume: number;
}

export interface StockListResponse {
  symbol: string;
  count: number;
  start_date: string | null;
  end_date: string | null;
  order: "asc" | "desc";
  source: string;
  cached: boolean;
  data: StockPrice[];
}

export interface StockSyncResponse {
  symbol: string;
  fetched_records: number;
  inserted_or_updated_records: number;
  latest_trading_date: string | null;
  source: string;
  synced_at: string;
}

export interface ForecastMetrics {
  model_mae_percent: number;
  baseline_mae_percent: number;
  directional_accuracy_percent: number;
  validation_observations: number;
  beats_baseline: boolean;
  brier_score?: number | null;
}

export interface ModelComparisonEntry {
  model_name: string;
  feature_set?:
    | "price_only"
    | "with_sentiment"
    | "with_context"
    | "with_sentiment_and_context";
  model_mae_percent: number;
  baseline_mae_percent: number;
  directional_accuracy_percent: number;
  validation_observations: number;
  beats_baseline: boolean;
  signal_status: "qualified" | "no_signal";
  selected: boolean;
}

export interface SentimentComparison {
  available: boolean;
  price_only_mae_percent?: number | null;
  with_sentiment_mae_percent?: number | null;
  sentiment_improves_mae?: boolean | null;
  selected_feature_set?:
    | "price_only"
    | "with_sentiment"
    | "with_context"
    | "with_sentiment_and_context";
}

export interface ReliabilityBin {
  bin_start_percent: number;
  bin_end_percent: number;
  mean_predicted_percent: number;
  observed_frequency_percent: number;
  sample_count: number;
}

export interface CalibrationSummary {
  method: string;
  brier_score: number;
  reliability_bins: ReliabilityBin[];
}

export interface HorizonForecast {
  horizon:
    | "1d"
    | "5d"
    | "20d"
    | "volatility"
    | "risk_adjusted"
    | "threshold_hit"
    | "max_drawdown_5d";
  label: string;
  predicted_return_percent?: number | null;
  predicted_volatility_percent?: number | null;
  predicted_price?: number | null;
  probability_up_percent?: number | null;
  predicted_value?: number | null;
  signal_status: "qualified" | "no_signal" | "insufficient_data";
  metrics?: ForecastMetrics | null;
}

export interface RegimeCalibrationEntry {
  regime: string;
  brier_score: number;
  sample_count: number;
  reliability_bins: ReliabilityBin[];
}

export interface RegimeSummary {
  regime: "insufficient_data" | "high_volatility" | "low_volatility" | "normal";
  label: string;
  current_volatility_percent: number;
  median_volatility_percent: number;
  volatility_ratio: number;
  gates_forecast: boolean;
}

export interface BacktestEquityPoint {
  step: number;
  strategy_cumulative_percent: number;
  buy_hold_cumulative_percent: number;
}

export interface BacktestSummary {
  strategy_sharpe: number;
  buy_hold_sharpe: number;
  strategy_max_drawdown_percent: number;
  buy_hold_max_drawdown_percent: number;
  strategy_hit_rate_percent: number;
  buy_hold_hit_rate_percent: number;
  trade_count: number;
  equity_curve: BacktestEquityPoint[];
  beats_buy_and_hold: boolean;
}

export interface FeatureImportanceEntry {
  name: string;
  importance: number;
  rank: number;
}

export interface ConformalSummary {
  method: string;
  confidence_level: number;
  residual_quantile: number;
  predicted_return_low_percent: number;
  predicted_return_high_percent: number;
}

export interface VolatilityModelSummary {
  method: string;
  ewma_volatility_percent: number;
  realized_volatility_percent: number;
  forecast_volatility_percent: number;
  risk_scalar: number;
}

export interface DriftSummary {
  available: boolean;
  drifted: boolean;
  mae_delta_percent?: number | null;
  brier_delta?: number | null;
  directional_accuracy_delta_percent?: number | null;
  message: string;
}

export interface ForecastResponse {
  id: number | null;
  symbol: string; as_of_date: string; latest_close: number;
  predicted_return_percent: number; predicted_price: number;
  price_range_low: number; price_range_high: number; probability_up_percent: number;
  training_observations: number; model_name: string; model_version: string;
  trained_at: string; disclaimer: string; signal_status: "qualified" | "no_signal";
  sentiment_features_used?: boolean;
  context_features_used?: boolean;
  sentiment_comparison?: SentimentComparison;
  model_comparison?: ModelComparisonEntry[];
  calibration?: CalibrationSummary | null;
  horizons?: HorizonForecast[];
  regime?: RegimeSummary | null;
  backtest?: BacktestSummary | null;
  feature_importance?: FeatureImportanceEntry[];
  conformal?: ConformalSummary | null;
  volatility_model?: VolatilityModelSummary | null;
  drift?: DriftSummary | null;
  regime_calibration?: RegimeCalibrationEntry[];
  path_7d?: PathDayForecast[];
  transfer_learning?: TransferLearningSummary | null;
  metrics: ForecastMetrics;
}

export interface PathDayForecast {
  day: number;
  predicted_open: number;
  predicted_close: number;
  predicted_open_return_percent: number;
  predicted_close_return_percent: number;
}

export interface TransferLearningSummary {
  available: boolean;
  from_scratch_seconds?: number | null;
  fine_tune_seconds?: number | null;
  speedup_percent?: number | null;
  message: string;
}

export interface FinancialReportResponse {
  symbol: string;
  markdown: string;
  html: string;
  generated_at: string;
  llm_brief?: string | null;
  llm_status?: "available" | "disabled" | "failed" | "skipped";
  llm_provider?: string | null;
  llm_model?: string | null;
  llm_message?: string;
  risk_notes?: string | null;
  risk_status?: "available" | "disabled" | "failed" | "skipped";
  risk_message?: string;
  news_digest?: string | null;
  news_digest_status?: "available" | "disabled" | "failed" | "skipped";
  news_digest_message?: string;
}

export interface AskReportResponse {
  symbol: string;
  question: string;
  answer?: string | null;
  refused: boolean;
  llm_status: "available" | "disabled" | "failed" | "skipped";
  llm_provider?: string | null;
  llm_model?: string | null;
  llm_message: string;
}

export interface BatchSyncItem {
  symbol: string;
  ok: boolean;
  inserted_or_updated_records: number;
  detail: string;
}

export interface BatchSyncResponse {
  count: number;
  data: BatchSyncItem[];
}

export interface ForecastHistoryResponse {
  symbol: string; count: number; data: ForecastResponse[];
}

export interface RankedSymbol {
  symbol: string;
  rank: number;
  score: number;
  signal_status: "qualified" | "no_signal" | "unavailable";
  predicted_return_percent?: number | null;
  probability_up_percent?: number | null;
  model_name?: string | null;
  regime?: string | null;
  drifted?: boolean | null;
  reason: string;
}

export interface RankResponse {
  count: number;
  retrain: boolean;
  data: RankedSymbol[];
  llm_explanation?: string | null;
  llm_status?: "available" | "disabled" | "failed" | "skipped";
  llm_provider?: string | null;
  llm_model?: string | null;
  llm_message?: string;
}

export interface PortfolioEquityPoint {
  step: number;
  equity_percent: number;
  cash_weight: number;
  invested_weight: number;
}

export interface PortfolioSimResponse {
  final_return_percent: number;
  max_drawdown_percent: number;
  sharpe: number;
  turnover: number;
  trade_count: number;
  cost_drag_percent: number;
  equity_curve: PortfolioEquityPoint[];
  symbols_used: string[];
}

export interface ExperimentRun {
  id: number;
  symbol: string;
  model_name: string;
  model_version: string;
  params: Record<string, unknown>;
  model_mae_percent: number;
  baseline_mae_percent: number;
  directional_accuracy_percent: number;
  brier_score?: number | null;
  strategy_sharpe?: number | null;
  signal_status: string;
  created_at: string;
}

export interface ExperimentListResponse {
  count: number;
  data: ExperimentRun[];
}

export interface NewsArticle {
  title: string; url: string; source: string; published_at: string; summary: string;
  banner_image: string | null; sentiment_label: string;
  sentiment_score: number; relevance_score: number;
}

export interface StockNewsResponse {
  symbol: string;
  count: number;
  cached: boolean;
  data: NewsArticle[];
  llm_summary?: string | null;
  llm_status?: "available" | "disabled" | "failed" | "skipped";
  llm_provider?: string | null;
  llm_model?: string | null;
  llm_message?: string;
}
