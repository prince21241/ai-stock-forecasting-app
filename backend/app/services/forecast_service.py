import asyncio
from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Literal

import numpy as np

from app.core.config import get_settings
from app.core.exceptions import AlphaVantageRateLimitError, MissingAPIKeyError
from app.repositories.experiment_repository import ExperimentRepository, experiment_to_read
from app.repositories.forecast_repository import ForecastRepository, to_response
from app.repositories.stock_repository import StockRepository
from app.schemas.forecast import (
    AskReportResponse,
    BacktestEquityPoint,
    BacktestSummary,
    CalibrationSummary,
    ConformalSummary,
    DriftSummary,
    ExperimentListResponse,
    FeatureImportanceEntry,
    FinancialReportResponse,
    ForecastMetrics,
    ForecastResponse,
    HorizonForecast,
    ModelComparisonEntry,
    PathDayForecast,
    PortfolioEquityPoint,
    PortfolioSimResponse,
    RankedSymbol,
    RankResponse,
    RegimeCalibrationEntry,
    RegimeSummary,
    ReliabilityBin,
    RetrainResponse,
    SentimentComparison,
    TransferLearningSummary,
    VolatilityModelSummary,
)
from app.services.alpha_vantage_context import AlphaVantageContextClient
from app.services.alpha_vantage_news import AlphaVantageNewsClient
from app.services.backtest_service import simulate_backtest
from app.services.conformal_service import conformal_prediction_interval
from app.services.context_features import ContextSeries, empty_context
from app.services.drift_service import assess_drift
from app.services.feature_importance_service import (
    importance_from_generic,
    importance_from_lightgbm,
    importance_from_ridge,
)
from app.services.forecast_calibration import calibrate_by_regime, calibrate_walk_forward
from app.services.forecast_features import (
    FeatureSet,
    TargetMode,
    build_feature_set,
    feature_count,
    latest_feature_row,
    minimum_training_rows,
)
from app.services.forecast_models import DEFAULT_MODELS
from app.services.forecast_models.advanced import (
    EnsembleState,
    RegimeConditionalRidgeModel,
    RegimeModelBundle,
)
from app.services.forecast_models.base import (
    ForecastModel,
    WalkForwardResult,
    walk_forward_evaluate,
)
from app.services.forecast_models.lstm_model import HAS_TORCH, LSTMForecastModel
from app.services.forecast_models.ridge import RidgeModelState
from app.services.llm_brief_service import (
    answer_report_question,
    digest_news,
    explain_ranking,
    generate_research_brief,
    rewrite_risk_notes,
)
from app.services.path_service import forecast_seven_day_path
from app.services.portfolio_sim_service import (
    align_walk_forward_regimes,
    simulate_watchlist_portfolio,
)
from app.services.regime_service import RegimeResult, detect_regime
from app.services.report_service import build_financial_report_markdown, markdown_to_simple_html
from app.services.volatility_model_service import forecast_volatility
from app.utils.validation import normalize_symbol

MINIMUM_PRICES = 100
MINIMUM_TRAINING_ROWS = 60
NEWS_FETCH_LIMIT = 200
QUALIFIED_DIRECTIONAL_ACCURACY = 0.55

FeatureSetLabel = Literal[
    "price_only",
    "with_sentiment",
    "with_context",
    "with_sentiment_and_context",
]

HORIZON_CONFIG: tuple[tuple[str, str, int, TargetMode], ...] = (
    ("1d", "Next trading day", 1, "return"),
    ("5d", "5 trading days", 5, "return"),
    ("20d", "20 trading days", 20, "return"),
    ("volatility", "Next-day volatility", 1, "volatility"),
    ("risk_adjusted", "Risk-adjusted next-day return", 1, "risk_adjusted"),
    ("threshold_hit", "Hit +1% in 5 days", 5, "threshold_hit"),
    ("max_drawdown_5d", "Next 5d max drawdown", 5, "max_drawdown_5d"),
)


class InsufficientForecastDataError(ValueError):
    pass


@dataclass(frozen=True)
class ModelEvaluation:
    model: ForecastModel
    evaluation: WalkForwardResult
    include_sentiment: bool
    include_context: bool = False


def _feature_set_label(
    include_sentiment: bool, include_context: bool
) -> FeatureSetLabel:
    if include_sentiment and include_context:
        return "with_sentiment_and_context"
    if include_sentiment:
        return "with_sentiment"
    if include_context:
        return "with_context"
    return "price_only"


def _signal_status(evaluation: WalkForwardResult) -> Literal["qualified", "no_signal"]:
    if evaluation.model_mae < evaluation.baseline_mae and (
        evaluation.directional_accuracy >= QUALIFIED_DIRECTIONAL_ACCURACY
    ):
        return "qualified"
    return "no_signal"


def _apply_regime_gate(
    evaluation: WalkForwardResult, regime: RegimeResult
) -> Literal["qualified", "no_signal"]:
    if regime.gates_forecast:
        return "no_signal"
    return _signal_status(evaluation)


def _regime_summary(regime: RegimeResult) -> RegimeSummary:
    return RegimeSummary(
        regime=regime.regime,
        label=regime.label,
        current_volatility_percent=regime.current_volatility_percent,
        median_volatility_percent=regime.median_volatility_percent,
        volatility_ratio=regime.volatility_ratio,
        gates_forecast=regime.gates_forecast,
    )


def _backtest_summary(evaluation: WalkForwardResult, *, model_qualified: bool) -> BacktestSummary:
    result = simulate_backtest(evaluation, model_qualified=model_qualified)
    return BacktestSummary(
        strategy_sharpe=result.strategy_sharpe,
        buy_hold_sharpe=result.buy_hold_sharpe,
        strategy_max_drawdown_percent=result.strategy_max_drawdown_percent,
        buy_hold_max_drawdown_percent=result.buy_hold_max_drawdown_percent,
        strategy_hit_rate_percent=result.strategy_hit_rate_percent,
        buy_hold_hit_rate_percent=result.buy_hold_hit_rate_percent,
        trade_count=result.trade_count,
        equity_curve=[
            BacktestEquityPoint(
                step=point.step,
                strategy_cumulative_percent=point.strategy_cumulative_percent,
                buy_hold_cumulative_percent=point.buy_hold_cumulative_percent,
            )
            for point in result.equity_curve
        ],
        beats_buy_and_hold=result.beats_buy_and_hold,
    )


def _metrics_from_evaluation(
    evaluation: WalkForwardResult, brier_score: float | None = None
) -> ForecastMetrics:
    return ForecastMetrics(
        model_mae_percent=round(evaluation.model_mae * 100, 3),
        baseline_mae_percent=round(evaluation.baseline_mae * 100, 3),
        directional_accuracy_percent=round(evaluation.directional_accuracy * 100, 1),
        validation_observations=len(evaluation.actuals),
        beats_baseline=evaluation.model_mae < evaluation.baseline_mae,
        brier_score=brier_score,
    )


def _comparison_entry(
    model_name: str,
    evaluation: WalkForwardResult,
    selected: bool,
    include_sentiment: bool,
    include_context: bool,
) -> ModelComparisonEntry:
    return ModelComparisonEntry(
        model_name=model_name,
        feature_set=_feature_set_label(include_sentiment, include_context),
        model_mae_percent=round(evaluation.model_mae * 100, 3),
        baseline_mae_percent=round(evaluation.baseline_mae * 100, 3),
        directional_accuracy_percent=round(evaluation.directional_accuracy * 100, 1),
        validation_observations=len(evaluation.actuals),
        beats_baseline=evaluation.model_mae < evaluation.baseline_mae,
        signal_status=_signal_status(evaluation),
        selected=selected,
    )


def _evaluate_models(
    models: tuple[ForecastModel, ...],
    dataset: FeatureSet,
    include_sentiment: bool,
    include_context: bool,
) -> list[ModelEvaluation]:
    training_rows = minimum_training_rows(len(dataset.targets), MINIMUM_TRAINING_ROWS)
    evaluations: list[ModelEvaluation] = []
    for model in models:
        evaluation = walk_forward_evaluate(
            model, dataset.values, dataset.targets, training_rows
        )
        if len(evaluation.actuals) == 0:
            continue
        evaluations.append(
            ModelEvaluation(model, evaluation, include_sentiment, include_context)
        )
    return evaluations


def _select_evaluation(evaluations: list[ModelEvaluation]) -> ModelEvaluation:
    return min(
        evaluations,
        key=lambda item: (
            item.evaluation.model_mae,
            -item.evaluation.directional_accuracy,
            item.model.name,
            0 if item.include_sentiment else 1,
            0 if item.include_context else 1,
        ),
    )


def _build_sentiment_comparison(
    price_only: ModelEvaluation | None,
    with_sentiment: ModelEvaluation | None,
    selected: ModelEvaluation,
    articles_available: bool,
) -> SentimentComparison:
    if not articles_available or price_only is None:
        return SentimentComparison(
            available=False,
            selected_feature_set=_feature_set_label(
                selected.include_sentiment, selected.include_context
            ),
        )
    price_mae = round(price_only.evaluation.model_mae * 100, 3)
    sentiment_mae = (
        round(with_sentiment.evaluation.model_mae * 100, 3) if with_sentiment else None
    )
    improves = sentiment_mae is not None and sentiment_mae < price_mae
    return SentimentComparison(
        available=True,
        price_only_mae_percent=price_mae,
        with_sentiment_mae_percent=sentiment_mae,
        sentiment_improves_mae=improves,
        selected_feature_set=_feature_set_label(
            selected.include_sentiment, selected.include_context
        ),
    )


def _feature_importance(
    selected: ModelEvaluation,
    fitted: object,
) -> list[FeatureImportanceEntry]:
    include_sentiment = selected.include_sentiment
    include_context = selected.include_context
    items = []
    if isinstance(fitted, RidgeModelState):
        items = importance_from_ridge(
            fitted.coefficients, include_sentiment, include_context
        )
    elif isinstance(fitted, RegimeModelBundle):
        items = importance_from_ridge(
            fitted.fallback.coefficients, include_sentiment, include_context
        )
    elif isinstance(fitted, EnsembleState):
        if isinstance(fitted.ridge_state, RidgeModelState):
            items = importance_from_ridge(
                fitted.ridge_state.coefficients, include_sentiment, include_context
            )
    elif hasattr(fitted, "feature_importances_"):
        items = importance_from_lightgbm(
            np.asarray(fitted.feature_importances_, dtype=float),
            include_sentiment,
            include_context,
        )
    else:
        items = importance_from_generic(
            np.ones(feature_count(include_sentiment, include_context)),
            include_sentiment,
            include_context,
        )
    return [
        FeatureImportanceEntry(name=item.name, importance=item.importance, rank=item.rank)
        for item in items
    ]


def _score_rank_candidate(forecast: ForecastResponse) -> tuple[float, str]:
    if forecast.signal_status != "qualified":
        return -1.0, "Not qualified by quality/regime gate"
    score = (
        forecast.probability_up_percent / 100.0
        + max(forecast.predicted_return_percent, 0.0) / 100.0
        + (0.1 if forecast.metrics.beats_baseline else 0.0)
    )
    if forecast.drift and forecast.drift.drifted:
        score -= 0.25
        return score, "Qualified but drifted versus prior run"
    return score, "Qualified setup"


def _context_available(context: ContextSeries) -> bool:
    return bool(
        context.spy_close
        or context.qqq_close
        or context.vix_close
        or context.treasury_10y
        or context.earnings_dates
        or context.options_iv
    )


def _regime_calibration_entries(
    evaluation: WalkForwardResult, close: np.ndarray
) -> list[RegimeCalibrationEntry]:
    labels = align_walk_forward_regimes(close, evaluation, detect_regime)
    return [
        RegimeCalibrationEntry(
            regime=slice_entry.regime,
            brier_score=slice_entry.brier_score,
            sample_count=slice_entry.sample_count,
            reliability_bins=[
                ReliabilityBin(
                    bin_start_percent=bin_entry.bin_start_percent,
                    bin_end_percent=bin_entry.bin_end_percent,
                    mean_predicted_percent=bin_entry.mean_predicted_percent,
                    observed_frequency_percent=bin_entry.observed_frequency_percent,
                    sample_count=bin_entry.sample_count,
                )
                for bin_entry in slice_entry.reliability_bins
            ],
        )
        for slice_entry in calibrate_by_regime(evaluation, labels)
    ]


class ForecastService:
    def __init__(
        self,
        stock_repository: StockRepository,
        forecast_repository: ForecastRepository,
        news_client: AlphaVantageNewsClient | None = None,
        context_client: AlphaVantageContextClient | None = None,
        experiment_repository: ExperimentRepository | None = None,
        models: tuple[ForecastModel, ...] = DEFAULT_MODELS,
    ) -> None:
        self.stock_repository = stock_repository
        self.forecast_repository = forecast_repository
        self.news_client = news_client
        self.context_client = context_client
        self.experiment_repository = experiment_repository
        self.models = models

    async def _load_news(self, symbol: str):
        if self.news_client is None:
            return None, False
        try:
            articles = await self.news_client.fetch(symbol, NEWS_FETCH_LIMIT)
        except (MissingAPIKeyError, AlphaVantageRateLimitError):
            # Price-only train/report still works when news is unavailable or throttled.
            return None, False
        except Exception:
            return None, False
        return articles, bool(articles)

    async def _close_map(self, symbol: str) -> dict[date, float]:
        rows = await self.stock_repository.get_all_prices_by_symbol(symbol)
        return {row.trading_date: float(row.close_price) for row in rows}

    async def _load_context(self, symbol: str) -> ContextSeries:
        spy = await self._close_map("SPY")
        qqq = await self._close_map("QQQ")
        vix = await self._close_map("VIX")
        treasury: dict[date, float] = {}
        earnings: tuple[date, ...] = ()
        if self.context_client is not None:
            try:
                treasury_rows = await self.context_client.fetch_treasury_10y()
                treasury = {
                    row.trading_date: float(row.close_price) for row in treasury_rows
                }
            except Exception:
                treasury = {}
            try:
                events = await self.context_client.fetch_earnings_dates(symbol)
                earnings = tuple(event.report_date for event in events)
            except Exception:
                earnings = ()
        # Options IV is not reliably free from Alpha Vantage; keep a zero proxy slot.
        return ContextSeries(spy, qqq, vix, treasury, earnings, {})

    def _evaluate_horizon(
        self,
        close: np.ndarray,
        high: np.ndarray,
        low: np.ndarray,
        volume: np.ndarray,
        record_dates: list[date],
        articles,
        context: ContextSeries,
        horizon_key: str,
        label: str,
        horizon_days: int,
        target_mode: TargetMode,
        selected_model: ForecastModel,
        include_sentiment: bool,
        include_context: bool,
        latest_close: float,
    ) -> HorizonForecast:
        dataset = build_feature_set(
            close,
            high,
            low,
            volume,
            record_dates,
            horizon_days=horizon_days,
            target_mode=target_mode,
            include_sentiment=include_sentiment,
            include_context=include_context,
            articles=articles,
            context=context,
        )
        training_rows = minimum_training_rows(len(dataset.targets), MINIMUM_TRAINING_ROWS)
        evaluation = walk_forward_evaluate(
            selected_model,
            dataset.values,
            dataset.targets,
            training_rows,
        )
        if len(evaluation.actuals) == 0:
            return HorizonForecast(
                horizon=horizon_key,  # type: ignore[arg-type]
                label=label,
                signal_status="insufficient_data",
            )

        final_model = selected_model.fit(dataset.values, dataset.targets)
        latest_row = latest_feature_row(
            close,
            high,
            low,
            volume,
            record_dates,
            include_sentiment=include_sentiment,
            include_context=include_context,
            articles=articles,
            context=context,
        )
        predicted_value = selected_model.predict(final_model, latest_row)
        calibration = None
        probability_up = None
        if target_mode in {"return", "risk_adjusted", "threshold_hit"}:
            calibration = calibrate_walk_forward(evaluation, predicted_value)
            probability_up = calibration.probability_up_percent

        metrics = _metrics_from_evaluation(
            evaluation,
            brier_score=calibration.brier_score if calibration else None,
        )
        if target_mode == "volatility":
            return HorizonForecast(
                horizon=horizon_key,  # type: ignore[arg-type]
                label=label,
                predicted_volatility_percent=round(predicted_value * 100, 3),
                signal_status=_signal_status(evaluation),
                metrics=metrics,
            )
        if target_mode == "risk_adjusted":
            return HorizonForecast(
                horizon=horizon_key,  # type: ignore[arg-type]
                label=label,
                predicted_value=round(float(predicted_value), 4),
                probability_up_percent=probability_up,
                signal_status=_signal_status(evaluation),
                metrics=metrics,
            )
        if target_mode == "threshold_hit":
            return HorizonForecast(
                horizon=horizon_key,  # type: ignore[arg-type]
                label=label,
                predicted_value=round(float(predicted_value), 4),
                probability_up_percent=probability_up,
                signal_status=_signal_status(evaluation),
                metrics=metrics,
            )
        if target_mode == "max_drawdown_5d":
            return HorizonForecast(
                horizon=horizon_key,  # type: ignore[arg-type]
                label=label,
                predicted_value=round(float(predicted_value) * 100, 3),
                signal_status=_signal_status(evaluation),
                metrics=metrics,
            )

        predicted_price = latest_close * (1 + predicted_value)
        return HorizonForecast(
            horizon=horizon_key,  # type: ignore[arg-type]
            label=label,
            predicted_return_percent=round(predicted_value * 100, 3),
            predicted_price=round(float(predicted_price), 4),
            probability_up_percent=probability_up,
            signal_status=_signal_status(evaluation),
            metrics=metrics,
        )

    async def _log_experiment(self, forecast: ForecastResponse) -> None:
        if self.experiment_repository is None:
            return
        await self.experiment_repository.save(
            symbol=forecast.symbol,
            model_name=forecast.model_name,
            model_version=forecast.model_version,
            params={
                "sentiment_features_used": forecast.sentiment_features_used,
                "context_features_used": forecast.context_features_used,
                "training_observations": forecast.training_observations,
                "horizons": [item.horizon for item in forecast.horizons],
            },
            model_mae_percent=forecast.metrics.model_mae_percent,
            baseline_mae_percent=forecast.metrics.baseline_mae_percent,
            directional_accuracy_percent=forecast.metrics.directional_accuracy_percent,
            brier_score=forecast.metrics.brier_score,
            strategy_sharpe=(
                forecast.backtest.strategy_sharpe if forecast.backtest else None
            ),
            signal_status=forecast.signal_status,
        )

    async def train_and_forecast(self, raw_symbol: str) -> ForecastResponse:
        symbol = normalize_symbol(raw_symbol)
        records = await self.stock_repository.get_all_prices_by_symbol(symbol)
        if len(records) < MINIMUM_PRICES:
            message = (
                f"At least {MINIMUM_PRICES} stored daily records are required; "
                f"{len(records)} found."
            )
            raise InsufficientForecastDataError(message)

        previous = await self.forecast_repository.get_latest(symbol)
        previous_response = to_response(previous) if previous else None

        articles, articles_available = await self._load_news(symbol)
        context = await self._load_context(symbol)
        use_context = _context_available(context)
        if not use_context:
            context = empty_context()

        record_dates = [row.trading_date for row in records]
        close = np.asarray([float(row.close_price) for row in records])
        open_ = np.asarray([float(row.open_price) for row in records])
        high = np.asarray([float(row.high_price) for row in records])
        low = np.asarray([float(row.low_price) for row in records])
        volume = np.asarray([float(row.volume) for row in records])

        models = (*self.models, RegimeConditionalRidgeModel(close=close))
        # LSTM is optional and expensive; measure transfer-learning timing separately.
        feature_variants = [(False, False)]
        if articles_available:
            feature_variants.append((True, False))
        if use_context:
            feature_variants.append((False, True))
        if articles_available and use_context:
            feature_variants.append((True, True))

        all_evaluations: list[ModelEvaluation] = []
        for include_sentiment, include_context in feature_variants:
            dataset = build_feature_set(
                close,
                high,
                low,
                volume,
                record_dates,
                include_sentiment=include_sentiment,
                include_context=include_context,
                articles=articles if include_sentiment else None,
                context=context if include_context else None,
            )
            all_evaluations.extend(
                _evaluate_models(
                    models, dataset, include_sentiment, include_context
                )
            )
        if not all_evaluations:
            raise InsufficientForecastDataError(
                "Not enough observations for walk-forward validation."
            )

        selected = _select_evaluation(all_evaluations)
        selected_dataset = build_feature_set(
            close,
            high,
            low,
            volume,
            record_dates,
            include_sentiment=selected.include_sentiment,
            include_context=selected.include_context,
            articles=articles if selected.include_sentiment else None,
            context=context if selected.include_context else None,
        )

        price_only_candidates = [
            item
            for item in all_evaluations
            if not item.include_sentiment and not item.include_context
        ]
        sentiment_candidates = [
            item for item in all_evaluations if item.include_sentiment and not item.include_context
        ]
        price_only_best = (
            min(
                price_only_candidates,
                key=lambda item: (item.evaluation.model_mae, item.model.name),
            )
            if price_only_candidates
            else None
        )
        with_sentiment_best = (
            min(
                sentiment_candidates,
                key=lambda item: (item.evaluation.model_mae, item.model.name),
            )
            if sentiment_candidates
            else None
        )

        comparison = [
            _comparison_entry(
                item.model.name,
                item.evaluation,
                selected=item.model.name == selected.model.name
                and item.include_sentiment == selected.include_sentiment
                and item.include_context == selected.include_context,
                include_sentiment=item.include_sentiment,
                include_context=item.include_context,
            )
            for item in all_evaluations
        ]
        sentiment_comparison = _build_sentiment_comparison(
            price_only_best,
            with_sentiment_best,
            selected,
            articles_available,
        )

        final_model = selected.model.fit(selected_dataset.values, selected_dataset.targets)
        latest_row = latest_feature_row(
            close,
            high,
            low,
            volume,
            record_dates,
            include_sentiment=selected.include_sentiment,
            include_context=selected.include_context,
            articles=articles if selected.include_sentiment else None,
            context=context if selected.include_context else None,
        )
        predicted_return = selected.model.predict(final_model, latest_row)
        calibration = calibrate_walk_forward(selected.evaluation, predicted_return)
        latest_close = float(close[-1])
        conformal = conformal_prediction_interval(
            selected.evaluation, predicted_return, latest_close
        )
        vol_model = forecast_volatility(close)

        horizons = [
            self._evaluate_horizon(
                close,
                high,
                low,
                volume,
                record_dates,
                articles if selected.include_sentiment else None,
                context if selected.include_context else empty_context(),
                horizon_key,
                label,
                horizon_days,
                target_mode,
                selected.model,
                selected.include_sentiment,
                selected.include_context,
                latest_close,
            )
            for horizon_key, label, horizon_days, target_mode in HORIZON_CONFIG
        ]
        horizons = [
            (
                HorizonForecast(
                    horizon=horizon.horizon,
                    label=horizon.label,
                    predicted_volatility_percent=vol_model.forecast_volatility_percent,
                    signal_status=horizon.signal_status,
                    metrics=horizon.metrics,
                )
                if horizon.horizon == "volatility"
                else horizon
            )
            for horizon in horizons
        ]

        now = datetime.now(UTC)
        regime = detect_regime(close)
        signal_status = _apply_regime_gate(selected.evaluation, regime)
        model_qualified = signal_status == "qualified"
        backtest = _backtest_summary(selected.evaluation, model_qualified=model_qualified)
        metrics = _metrics_from_evaluation(
            selected.evaluation, brier_score=calibration.brier_score
        )
        drift = assess_drift(
            current_mae_percent=metrics.model_mae_percent,
            current_brier=calibration.brier_score,
            current_directional_accuracy_percent=metrics.directional_accuracy_percent,
            previous_mae_percent=(
                previous_response.metrics.model_mae_percent if previous_response else None
            ),
            previous_brier=(
                previous_response.metrics.brier_score if previous_response else None
            ),
            previous_directional_accuracy_percent=(
                previous_response.metrics.directional_accuracy_percent
                if previous_response
                else None
            ),
        )
        if drift.drifted and signal_status == "qualified":
            signal_status = "no_signal"
            model_qualified = False
            backtest = _backtest_summary(selected.evaluation, model_qualified=False)

        path_result = forecast_seven_day_path(close, open_, volume)
        path_7d = [
            PathDayForecast(
                day=point.day,
                predicted_open=point.predicted_open,
                predicted_close=point.predicted_close,
                predicted_open_return_percent=point.predicted_open_return_percent,
                predicted_close_return_percent=point.predicted_close_return_percent,
            )
            for point in path_result.points
        ]
        transfer_learning = None
        if HAS_TORCH:
            probe = LSTMForecastModel(epochs=8, fine_tune_epochs=3)
            try:
                sample = min(len(selected_dataset.targets), 120)
                probe.fit(selected_dataset.values[-sample:], selected_dataset.targets[-sample:])
                timing = probe.last_timing
                transfer_learning = TransferLearningSummary(
                    available=timing.available,
                    from_scratch_seconds=timing.from_scratch_seconds,
                    fine_tune_seconds=timing.fine_tune_seconds,
                    speedup_percent=timing.speedup_percent,
                    message=timing.message,
                )
            except Exception:
                transfer_learning = TransferLearningSummary(
                    available=False,
                    message="LSTM transfer-learning probe failed for this run.",
                )
        else:
            transfer_learning = TransferLearningSummary(
                available=False,
                message="Install optional backend extra `lstm` (PyTorch) to enable LSTM timing.",
            )

        forecast = ForecastResponse(
            symbol=symbol,
            as_of_date=records[-1].trading_date,
            latest_close=round(latest_close, 4),
            predicted_return_percent=round(predicted_return * 100, 3),
            predicted_price=round(latest_close * (1 + predicted_return), 4),
            price_range_low=conformal.price_range_low,
            price_range_high=conformal.price_range_high,
            probability_up_percent=calibration.probability_up_percent,
            training_observations=len(selected_dataset.targets),
            model_name=selected.model.name,
            model_version=f"{symbol}-{records[-1].trading_date.isoformat()}-{len(records)}",
            trained_at=now,
            sentiment_features_used=selected.include_sentiment,
            context_features_used=selected.include_context,
            sentiment_comparison=sentiment_comparison,
            model_comparison=comparison,
            calibration=CalibrationSummary(
                method=calibration.method,
                brier_score=calibration.brier_score,
                reliability_bins=[
                    ReliabilityBin(
                        bin_start_percent=bin_entry.bin_start_percent,
                        bin_end_percent=bin_entry.bin_end_percent,
                        mean_predicted_percent=bin_entry.mean_predicted_percent,
                        observed_frequency_percent=bin_entry.observed_frequency_percent,
                        sample_count=bin_entry.sample_count,
                    )
                    for bin_entry in calibration.reliability_bins
                ],
            ),
            horizons=horizons,
            regime=_regime_summary(regime),
            backtest=backtest,
            feature_importance=_feature_importance(selected, final_model),
            conformal=ConformalSummary(
                method=conformal.method,
                confidence_level=conformal.confidence_level,
                residual_quantile=round(conformal.residual_quantile * 100, 3),
                predicted_return_low_percent=round(
                    conformal.predicted_return_low * 100, 3
                ),
                predicted_return_high_percent=round(
                    conformal.predicted_return_high * 100, 3
                ),
            ),
            volatility_model=VolatilityModelSummary(
                method=vol_model.method,
                ewma_volatility_percent=vol_model.ewma_volatility_percent,
                realized_volatility_percent=vol_model.realized_volatility_percent,
                forecast_volatility_percent=vol_model.forecast_volatility_percent,
                risk_scalar=vol_model.risk_scalar,
            ),
            drift=DriftSummary(
                available=drift.available,
                drifted=drift.drifted,
                mae_delta_percent=drift.mae_delta_percent,
                brier_delta=drift.brier_delta,
                directional_accuracy_delta_percent=drift.directional_accuracy_delta_percent,
                message=drift.message,
            ),
            regime_calibration=_regime_calibration_entries(selected.evaluation, close),
            path_7d=path_7d,
            transfer_learning=transfer_learning,
            signal_status=signal_status,
            metrics=metrics,
        )
        saved = to_response(await self.forecast_repository.save(forecast))
        await self._log_experiment(saved)
        return saved

    async def build_report(self, raw_symbol: str) -> FinancialReportResponse:
        symbol = normalize_symbol(raw_symbol)
        forecast = await self.get_latest(symbol)
        if forecast is None:
            forecast = await self.train_and_forecast(symbol)
        articles, _ = await self._load_news(symbol)
        markdown = build_financial_report_markdown(forecast, articles or [])
        settings = get_settings()
        risk_context = {
            "symbol": forecast.symbol,
            "signal_status": forecast.signal_status,
            "predicted_return_percent": forecast.predicted_return_percent,
            "probability_up_percent": forecast.probability_up_percent,
            "price_range_low": forecast.price_range_low,
            "price_range_high": forecast.price_range_high,
            "metrics": forecast.metrics.model_dump(),
            "regime": forecast.regime.model_dump() if forecast.regime else None,
            "conformal": forecast.conformal.model_dump() if forecast.conformal else None,
            "disclaimer": forecast.disclaimer,
        }
        headlines = [
            {
                "title": article.title,
                "published_at": article.published_at.isoformat(),
                "sentiment_label": article.sentiment_label,
                "source": article.source,
            }
            for article in (articles or [])[:8]
        ]
        forecast_snapshot = {
            "symbol": forecast.symbol,
            "signal_status": forecast.signal_status,
            "predicted_return_percent": forecast.predicted_return_percent,
            "probability_up_percent": forecast.probability_up_percent,
            "model_name": forecast.model_name,
        }
        brief, risk, news = await asyncio.gather(
            generate_research_brief(markdown, settings),
            rewrite_risk_notes(risk_context, settings),
            digest_news(
                headlines=headlines,
                forecast_snapshot=forecast_snapshot,
                settings=settings,
            ),
        )
        return FinancialReportResponse(
            symbol=symbol,
            markdown=markdown,
            html=markdown_to_simple_html(markdown),
            generated_at=datetime.now(UTC),
            llm_brief=brief.brief,
            llm_status=brief.status,
            llm_provider=brief.provider,
            llm_model=brief.model,
            llm_message=brief.message,
            risk_notes=risk.text,
            risk_status=risk.status,
            risk_message=risk.message,
            news_digest=news.text,
            news_digest_status=news.status,
            news_digest_message=news.message,
        )

    async def ask_about_report(self, raw_symbol: str, question: str) -> AskReportResponse:
        symbol = normalize_symbol(raw_symbol)
        forecast = await self.get_latest(symbol)
        if forecast is None:
            raise InsufficientForecastDataError(
                "No stored forecast found. Train a forecast before asking about the report."
            )
        articles, _ = await self._load_news(symbol)
        markdown = build_financial_report_markdown(forecast, articles or [])
        forecast_context = {
            "symbol": forecast.symbol,
            "as_of_date": forecast.as_of_date.isoformat(),
            "latest_close": forecast.latest_close,
            "predicted_return_percent": forecast.predicted_return_percent,
            "predicted_price": forecast.predicted_price,
            "probability_up_percent": forecast.probability_up_percent,
            "signal_status": forecast.signal_status,
            "model_name": forecast.model_name,
            "metrics": forecast.metrics.model_dump(),
            "regime": forecast.regime.model_dump() if forecast.regime else None,
            "disclaimer": forecast.disclaimer,
        }
        result = await answer_report_question(
            question=question,
            report_markdown=markdown,
            forecast_context=forecast_context,
            settings=get_settings(),
        )
        return AskReportResponse(
            symbol=symbol,
            question=question.strip(),
            answer=result.text,
            refused=result.refused,
            llm_status=result.status,
            llm_provider=result.provider,
            llm_model=result.model,
            llm_message=result.message,
        )

    async def simulate_portfolio(
        self,
        symbols: list[str],
        *,
        transaction_cost_bps: float = 5.0,
        retrain: bool = False,
    ) -> PortfolioSimResponse:
        symbol_returns: dict[str, np.ndarray] = {}
        symbol_signals: dict[str, np.ndarray] = {}
        used: list[str] = []
        for raw in symbols:
            symbol = normalize_symbol(raw)
            try:
                if retrain:
                    await self.train_and_forecast(symbol)
                records = await self.stock_repository.get_all_prices_by_symbol(symbol)
                if len(records) < MINIMUM_PRICES:
                    continue
                close = np.asarray([float(row.close_price) for row in records])
                high = np.asarray([float(row.high_price) for row in records])
                low = np.asarray([float(row.low_price) for row in records])
                volume = np.asarray([float(row.volume) for row in records])
                dates = [row.trading_date for row in records]
                dataset = build_feature_set(close, high, low, volume, dates)
                training_rows = minimum_training_rows(
                    len(dataset.targets), MINIMUM_TRAINING_ROWS
                )
                model = self.models[0]
                evaluation = walk_forward_evaluate(
                    model, dataset.values, dataset.targets, training_rows
                )
                if len(evaluation.actuals) == 0:
                    continue
                symbol_returns[symbol] = np.asarray(evaluation.actuals, dtype=float)
                symbol_signals[symbol] = np.asarray(evaluation.predictions, dtype=float)
                used.append(symbol)
            except InsufficientForecastDataError:
                continue

        result = simulate_watchlist_portfolio(
            symbol_returns,
            symbol_signals,
            transaction_cost_bps=transaction_cost_bps,
        )
        return PortfolioSimResponse(
            final_return_percent=result.final_return_percent,
            max_drawdown_percent=result.max_drawdown_percent,
            sharpe=result.sharpe,
            turnover=result.turnover,
            trade_count=result.trade_count,
            cost_drag_percent=result.cost_drag_percent,
            equity_curve=[
                PortfolioEquityPoint(
                    step=point.step,
                    equity_percent=point.equity_percent,
                    cash_weight=point.cash_weight,
                    invested_weight=point.invested_weight,
                )
                for point in result.equity_curve
            ],
            symbols_used=used,
        )

    async def list_experiments(
        self, limit: int = 50, symbol: str | None = None
    ) -> ExperimentListResponse:
        if self.experiment_repository is None:
            return ExperimentListResponse(count=0, data=[])
        runs = await self.experiment_repository.list_recent(
            limit=limit,
            symbol=normalize_symbol(symbol) if symbol else None,
        )
        data = [experiment_to_read(run) for run in runs]
        return ExperimentListResponse(count=len(data), data=data)

    async def rank_symbols(self, symbols: list[str], *, retrain: bool = False) -> RankResponse:
        # Build plain dicts first — RankedSymbol.rank is ge=1 and must be assigned after sort.
        candidates: list[dict] = []
        for raw in symbols:
            symbol = normalize_symbol(raw)
            try:
                forecast = (
                    await self.train_and_forecast(symbol)
                    if retrain
                    else await self.get_latest(symbol)
                )
            except InsufficientForecastDataError as exc:
                candidates.append(
                    {
                        "symbol": symbol,
                        "score": -999.0,
                        "signal_status": "unavailable",
                        "reason": str(exc),
                    }
                )
                continue
            if forecast is None:
                candidates.append(
                    {
                        "symbol": symbol,
                        "score": -999.0,
                        "signal_status": "unavailable",
                        "reason": "No stored forecast; sync/train first or set retrain=true.",
                    }
                )
                continue
            score, reason = _score_rank_candidate(forecast)
            candidates.append(
                {
                    "symbol": symbol,
                    "score": round(score, 4),
                    "signal_status": forecast.signal_status,
                    "predicted_return_percent": forecast.predicted_return_percent,
                    "probability_up_percent": forecast.probability_up_percent,
                    "model_name": forecast.model_name,
                    "regime": forecast.regime.regime if forecast.regime else None,
                    "drifted": forecast.drift.drifted if forecast.drift else None,
                    "reason": reason,
                }
            )
        candidates.sort(key=lambda item: item["score"], reverse=True)
        data = [
            RankedSymbol(rank=index + 1, **candidate)
            for index, candidate in enumerate(candidates)
        ]
        explanation = await explain_ranking(
            [item.model_dump() for item in data],
            get_settings(),
        )
        return RankResponse(
            count=len(data),
            retrain=retrain,
            data=data,
            llm_explanation=explanation.text,
            llm_status=explanation.status,
            llm_provider=explanation.provider,
            llm_model=explanation.model,
            llm_message=explanation.message,
        )

    async def retrain_symbols(self, symbols: list[str]) -> RetrainResponse:
        forecasts: list[ForecastResponse] = []
        for raw in symbols:
            try:
                forecasts.append(await self.train_and_forecast(raw))
            except InsufficientForecastDataError:
                continue
        drifted_count = sum(1 for item in forecasts if item.drift and item.drift.drifted)
        return RetrainResponse(
            count=len(forecasts),
            drifted_count=drifted_count,
            data=forecasts,
        )

    async def get_latest(self, raw_symbol: str) -> ForecastResponse | None:
        run = await self.forecast_repository.get_latest(normalize_symbol(raw_symbol))
        return to_response(run) if run else None

    async def get_history(self, raw_symbol: str, limit: int) -> list[ForecastResponse]:
        symbol = normalize_symbol(raw_symbol)
        runs = await self.forecast_repository.get_history(symbol, limit)
        return [to_response(run) for run in runs]
