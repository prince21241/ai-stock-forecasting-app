import json

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.forecast_run import ForecastRun
from app.schemas.forecast import (
    BacktestSummary,
    CalibrationSummary,
    ConformalSummary,
    DriftSummary,
    FeatureImportanceEntry,
    ForecastMetrics,
    ForecastResponse,
    HorizonForecast,
    ModelComparisonEntry,
    PathDayForecast,
    RegimeCalibrationEntry,
    RegimeSummary,
    SentimentComparison,
    TransferLearningSummary,
    VolatilityModelSummary,
)


def to_response(run: ForecastRun) -> ForecastResponse:
    comparison = [
        ModelComparisonEntry.model_validate(entry)
        for entry in json.loads(run.model_comparison_json or "[]")
    ]
    sentiment_raw = json.loads(run.sentiment_comparison_json or "{}")
    if not isinstance(sentiment_raw, dict):
        sentiment_raw = {}
    if "available" not in sentiment_raw:
        sentiment_raw = {"available": False, **sentiment_raw}
    sentiment_comparison = SentimentComparison.model_validate(sentiment_raw)
    calibration = (
        CalibrationSummary.model_validate(json.loads(run.calibration_json))
        if run.calibration_json
        else None
    )
    horizons = [
        HorizonForecast.model_validate(entry)
        for entry in json.loads(run.horizons_json or "[]")
    ]
    regime = (
        RegimeSummary.model_validate(json.loads(run.regime_json))
        if run.regime_json
        else None
    )
    backtest = (
        BacktestSummary.model_validate(json.loads(run.backtest_json))
        if run.backtest_json
        else None
    )
    feature_importance = [
        FeatureImportanceEntry.model_validate(entry)
        for entry in json.loads(getattr(run, "feature_importance_json", None) or "[]")
    ]
    conformal = (
        ConformalSummary.model_validate(json.loads(run.conformal_json))
        if getattr(run, "conformal_json", None)
        else None
    )
    volatility_model = (
        VolatilityModelSummary.model_validate(json.loads(run.volatility_model_json))
        if getattr(run, "volatility_model_json", None)
        else None
    )
    drift = (
        DriftSummary.model_validate(json.loads(run.drift_json))
        if getattr(run, "drift_json", None)
        else None
    )
    regime_calibration = [
        RegimeCalibrationEntry.model_validate(entry)
        for entry in json.loads(getattr(run, "regime_calibration_json", None) or "[]")
    ]
    path_7d = [
        PathDayForecast.model_validate(entry)
        for entry in json.loads(getattr(run, "path_7d_json", None) or "[]")
    ]
    transfer_learning = (
        TransferLearningSummary.model_validate(json.loads(run.transfer_learning_json))
        if getattr(run, "transfer_learning_json", None)
        else None
    )
    return ForecastResponse(
        id=run.id,
        symbol=run.symbol,
        as_of_date=run.as_of_date,
        latest_close=run.latest_close,
        predicted_return_percent=run.predicted_return_percent,
        predicted_price=run.predicted_price,
        price_range_low=run.price_range_low,
        price_range_high=run.price_range_high,
        probability_up_percent=run.probability_up_percent,
        training_observations=run.training_observations,
        model_name=run.model_name,
        model_version=run.model_version,
        trained_at=run.trained_at,
        sentiment_features_used=run.sentiment_features_used,
        context_features_used=bool(getattr(run, "context_features_used", False)),
        sentiment_comparison=sentiment_comparison,
        model_comparison=comparison,
        calibration=calibration,
        horizons=horizons,
        regime=regime,
        backtest=backtest,
        feature_importance=feature_importance,
        conformal=conformal,
        volatility_model=volatility_model,
        drift=drift,
        regime_calibration=regime_calibration,
        path_7d=path_7d,
        transfer_learning=transfer_learning,
        signal_status=run.signal_status,
        metrics=ForecastMetrics(
            model_mae_percent=run.model_mae_percent,
            baseline_mae_percent=run.baseline_mae_percent,
            directional_accuracy_percent=run.directional_accuracy_percent,
            validation_observations=run.validation_observations,
            beats_baseline=run.beats_baseline,
            brier_score=json.loads(run.calibration_json).get("brier_score")
            if run.calibration_json
            else None,
        ),
    )


class ForecastRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def save(self, forecast: ForecastResponse) -> ForecastRun:
        values = forecast.model_dump(
            exclude={
                "id",
                "metrics",
                "disclaimer",
                "model_comparison",
                "sentiment_comparison",
                "calibration",
                "horizons",
                "regime",
                "backtest",
                "feature_importance",
                "conformal",
                "volatility_model",
                "drift",
                "regime_calibration",
                "path_7d",
                "transfer_learning",
            }
        )
        values.update(forecast.metrics.model_dump(exclude={"brier_score"}))
        values["model_comparison_json"] = json.dumps(
            [entry.model_dump(mode="json") for entry in forecast.model_comparison]
        )
        values["sentiment_comparison_json"] = json.dumps(
            forecast.sentiment_comparison.model_dump(mode="json")
        )
        values["calibration_json"] = (
            json.dumps(forecast.calibration.model_dump(mode="json"))
            if forecast.calibration
            else None
        )
        values["horizons_json"] = json.dumps(
            [horizon.model_dump(mode="json") for horizon in forecast.horizons]
        )
        values["regime_json"] = (
            json.dumps(forecast.regime.model_dump(mode="json")) if forecast.regime else None
        )
        values["backtest_json"] = (
            json.dumps(forecast.backtest.model_dump(mode="json"))
            if forecast.backtest
            else None
        )
        values["feature_importance_json"] = json.dumps(
            [entry.model_dump(mode="json") for entry in forecast.feature_importance]
        )
        values["conformal_json"] = (
            json.dumps(forecast.conformal.model_dump(mode="json"))
            if forecast.conformal
            else None
        )
        values["volatility_model_json"] = (
            json.dumps(forecast.volatility_model.model_dump(mode="json"))
            if forecast.volatility_model
            else None
        )
        values["drift_json"] = (
            json.dumps(forecast.drift.model_dump(mode="json")) if forecast.drift else None
        )
        values["regime_calibration_json"] = json.dumps(
            [entry.model_dump(mode="json") for entry in forecast.regime_calibration]
        )
        values["path_7d_json"] = json.dumps(
            [entry.model_dump(mode="json") for entry in forecast.path_7d]
        )
        values["transfer_learning_json"] = (
            json.dumps(forecast.transfer_learning.model_dump(mode="json"))
            if forecast.transfer_learning
            else None
        )
        run = ForecastRun(**values)
        self.session.add(run)
        await self.session.commit()
        await self.session.refresh(run)
        return run

    async def get_latest(self, symbol: str) -> ForecastRun | None:
        return await self.session.scalar(
            select(ForecastRun)
            .where(ForecastRun.symbol == symbol)
            .order_by(ForecastRun.trained_at.desc(), ForecastRun.id.desc())
            .limit(1)
        )

    async def get_history(self, symbol: str, limit: int = 10) -> list[ForecastRun]:
        result = await self.session.scalars(
            select(ForecastRun)
            .where(ForecastRun.symbol == symbol)
            .order_by(ForecastRun.trained_at.desc(), ForecastRun.id.desc())
            .limit(limit)
        )
        return list(result.all())
