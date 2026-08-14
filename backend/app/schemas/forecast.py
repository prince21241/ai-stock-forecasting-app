from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field


class ForecastMetrics(BaseModel):
    model_mae_percent: float = Field(ge=0)
    baseline_mae_percent: float = Field(ge=0)
    directional_accuracy_percent: float = Field(ge=0, le=100)
    validation_observations: int = Field(gt=0)
    beats_baseline: bool
    brier_score: float | None = Field(default=None, ge=0, le=1)


class ModelComparisonEntry(BaseModel):
    model_name: str
    feature_set: Literal[
        "price_only",
        "with_sentiment",
        "with_context",
        "with_sentiment_and_context",
    ] = "price_only"
    model_mae_percent: float = Field(ge=0)
    baseline_mae_percent: float = Field(ge=0)
    directional_accuracy_percent: float = Field(ge=0, le=100)
    validation_observations: int = Field(gt=0)
    beats_baseline: bool
    signal_status: Literal["qualified", "no_signal"]
    selected: bool


class SentimentComparison(BaseModel):
    available: bool = False
    price_only_mae_percent: float | None = Field(default=None, ge=0)
    with_sentiment_mae_percent: float | None = Field(default=None, ge=0)
    sentiment_improves_mae: bool | None = None
    selected_feature_set: Literal[
        "price_only",
        "with_sentiment",
        "with_context",
        "with_sentiment_and_context",
    ] = "price_only"


class ReliabilityBin(BaseModel):
    bin_start_percent: float = Field(ge=0, le=100)
    bin_end_percent: float = Field(ge=0, le=100)
    mean_predicted_percent: float = Field(ge=0, le=100)
    observed_frequency_percent: float = Field(ge=0, le=100)
    sample_count: int = Field(gt=0)


class CalibrationSummary(BaseModel):
    method: str
    brier_score: float = Field(ge=0, le=1)
    reliability_bins: list[ReliabilityBin] = Field(default_factory=list)


class HorizonForecast(BaseModel):
    horizon: Literal[
        "1d",
        "5d",
        "20d",
        "volatility",
        "risk_adjusted",
        "threshold_hit",
        "max_drawdown_5d",
    ]
    label: str
    predicted_return_percent: float | None = None
    predicted_volatility_percent: float | None = Field(default=None, ge=0)
    predicted_price: float | None = Field(default=None, gt=0)
    probability_up_percent: float | None = Field(default=None, ge=0, le=100)
    predicted_value: float | None = None
    signal_status: Literal["qualified", "no_signal", "insufficient_data"]
    metrics: ForecastMetrics | None = None


class RegimeCalibrationEntry(BaseModel):
    regime: str
    brier_score: float = Field(ge=0, le=1)
    sample_count: int = Field(gt=0)
    reliability_bins: list[ReliabilityBin] = Field(default_factory=list)


class RegimeSummary(BaseModel):
    regime: Literal["insufficient_data", "high_volatility", "low_volatility", "normal"]
    label: str
    current_volatility_percent: float = Field(ge=0)
    median_volatility_percent: float = Field(ge=0)
    volatility_ratio: float = Field(gt=0)
    gates_forecast: bool


class BacktestEquityPoint(BaseModel):
    step: int = Field(gt=0)
    strategy_cumulative_percent: float
    buy_hold_cumulative_percent: float


class BacktestSummary(BaseModel):
    strategy_sharpe: float
    buy_hold_sharpe: float
    strategy_max_drawdown_percent: float
    buy_hold_max_drawdown_percent: float
    strategy_hit_rate_percent: float = Field(ge=0, le=100)
    buy_hold_hit_rate_percent: float = Field(ge=0, le=100)
    trade_count: int = Field(ge=0)
    equity_curve: list[BacktestEquityPoint] = Field(default_factory=list)
    beats_buy_and_hold: bool


class FeatureImportanceEntry(BaseModel):
    name: str
    importance: float = Field(ge=0, le=1)
    rank: int = Field(ge=1)


class ConformalSummary(BaseModel):
    method: str
    confidence_level: float = Field(gt=0, le=1)
    residual_quantile: float = Field(ge=0)
    predicted_return_low_percent: float
    predicted_return_high_percent: float


class VolatilityModelSummary(BaseModel):
    method: str
    ewma_volatility_percent: float = Field(ge=0)
    realized_volatility_percent: float = Field(ge=0)
    forecast_volatility_percent: float = Field(ge=0)
    risk_scalar: float = Field(gt=0)


class DriftSummary(BaseModel):
    available: bool
    drifted: bool
    mae_delta_percent: float | None = None
    brier_delta: float | None = None
    directional_accuracy_delta_percent: float | None = None
    message: str


class PathDayForecast(BaseModel):
    day: int = Field(ge=1, le=7)
    predicted_open: float = Field(gt=0)
    predicted_close: float = Field(gt=0)
    predicted_open_return_percent: float
    predicted_close_return_percent: float


class TransferLearningSummary(BaseModel):
    available: bool
    from_scratch_seconds: float | None = None
    fine_tune_seconds: float | None = None
    speedup_percent: float | None = None
    message: str


class ForecastResponse(BaseModel):
    id: int | None = None
    symbol: str
    as_of_date: date
    latest_close: float = Field(gt=0)
    predicted_return_percent: float
    predicted_price: float = Field(gt=0)
    price_range_low: float = Field(gt=0)
    price_range_high: float = Field(gt=0)
    probability_up_percent: float = Field(ge=0, le=100)
    training_observations: int
    model_name: str
    model_version: str
    trained_at: datetime
    sentiment_features_used: bool = False
    sentiment_comparison: SentimentComparison = Field(default_factory=SentimentComparison)
    model_comparison: list[ModelComparisonEntry] = Field(default_factory=list)
    calibration: CalibrationSummary | None = None
    horizons: list[HorizonForecast] = Field(default_factory=list)
    regime: RegimeSummary | None = None
    backtest: BacktestSummary | None = None
    feature_importance: list[FeatureImportanceEntry] = Field(default_factory=list)
    conformal: ConformalSummary | None = None
    volatility_model: VolatilityModelSummary | None = None
    drift: DriftSummary | None = None
    regime_calibration: list[RegimeCalibrationEntry] = Field(default_factory=list)
    context_features_used: bool = False
    path_7d: list[PathDayForecast] = Field(default_factory=list)
    transfer_learning: TransferLearningSummary | None = None
    signal_status: Literal["qualified", "no_signal"]
    metrics: ForecastMetrics
    disclaimer: str = (
        "Experimental forecast for research only; not investment advice. "
        "Calibrated probabilities are in-sample Platt estimates. "
        "Conformal intervals, ensembles, and regime-conditional models are educational Phase 3 ML."
    )


class ForecastHistoryResponse(BaseModel):
    symbol: str
    count: int
    data: list[ForecastResponse]


class FinancialReportResponse(BaseModel):
    symbol: str
    markdown: str
    html: str
    generated_at: datetime
    llm_brief: str | None = None
    llm_status: Literal["available", "disabled", "failed", "skipped"] = "disabled"
    llm_provider: str | None = None
    llm_model: str | None = None
    llm_message: str = ""
    risk_notes: str | None = None
    risk_status: Literal["available", "disabled", "failed", "skipped"] = "disabled"
    risk_message: str = ""
    news_digest: str | None = None
    news_digest_status: Literal["available", "disabled", "failed", "skipped"] = "disabled"
    news_digest_message: str = ""


class AskReportRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)


class AskReportResponse(BaseModel):
    symbol: str
    question: str
    answer: str | None = None
    refused: bool = False
    llm_status: Literal["available", "disabled", "failed", "skipped"] = "disabled"
    llm_provider: str | None = None
    llm_model: str | None = None
    llm_message: str = ""


class BatchSyncRequest(BaseModel):
    symbols: list[str] = Field(min_length=1, max_length=20)


class BatchSyncItem(BaseModel):
    symbol: str
    ok: bool
    inserted_or_updated_records: int = 0
    detail: str = ""


class BatchSyncResponse(BaseModel):
    count: int
    data: list[BatchSyncItem]


class RankRequest(BaseModel):
    symbols: list[str] = Field(min_length=1, max_length=20)
    retrain: bool = False


class RankedSymbol(BaseModel):
    symbol: str
    rank: int = Field(ge=1)
    score: float
    signal_status: Literal["qualified", "no_signal", "unavailable"]
    predicted_return_percent: float | None = None
    probability_up_percent: float | None = None
    model_name: str | None = None
    regime: str | None = None
    drifted: bool | None = None
    reason: str


class RankResponse(BaseModel):
    count: int
    retrain: bool
    data: list[RankedSymbol]
    llm_explanation: str | None = None
    llm_status: Literal["available", "disabled", "failed", "skipped"] = "disabled"
    llm_provider: str | None = None
    llm_model: str | None = None
    llm_message: str = ""


class RetrainRequest(BaseModel):
    symbols: list[str] = Field(min_length=1, max_length=20)


class RetrainResponse(BaseModel):
    count: int
    drifted_count: int
    data: list[ForecastResponse]


class PortfolioSimRequest(BaseModel):
    symbols: list[str] = Field(min_length=1, max_length=20)
    transaction_cost_bps: float = Field(default=5.0, ge=0, le=100)
    retrain: bool = False


class PortfolioEquityPoint(BaseModel):
    step: int
    equity_percent: float
    cash_weight: float
    invested_weight: float


class PortfolioSimResponse(BaseModel):
    final_return_percent: float
    max_drawdown_percent: float
    sharpe: float
    turnover: float
    trade_count: int
    cost_drag_percent: float
    equity_curve: list[PortfolioEquityPoint]
    symbols_used: list[str]


class ExperimentRunRead(BaseModel):
    id: int
    symbol: str
    model_name: str
    model_version: str
    params: dict
    model_mae_percent: float
    baseline_mae_percent: float
    directional_accuracy_percent: float
    brier_score: float | None = None
    strategy_sharpe: float | None = None
    signal_status: str
    created_at: datetime


class ExperimentListResponse(BaseModel):
    count: int
    data: list[ExperimentRunRead]
