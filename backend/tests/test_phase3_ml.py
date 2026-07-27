import numpy as np

from app.services.conformal_service import conformal_prediction_interval
from app.services.drift_service import assess_drift
from app.services.feature_importance_service import importance_from_ridge
from app.services.forecast_models.base import WalkForwardResult
from app.services.volatility_model_service import forecast_volatility


def test_feature_importance_ranks_ridge_coefficients() -> None:
    coefficients = np.asarray([0.0, 0.4, 0.1, 0.2, 0.05, 0.05, 0.05, 0.05, 0.05, 0.05])
    items = importance_from_ridge(coefficients, include_sentiment=False)
    assert items[0].rank == 1
    assert items[0].name == "prev_return"
    assert abs(sum(item.importance for item in items) - 1.0) < 1e-6


def test_conformal_interval_uses_residuals() -> None:
    evaluation = WalkForwardResult(
        predictions=np.array([0.01, 0.02, -0.01]),
        actuals=np.array([0.02, 0.01, 0.0]),
    )
    result = conformal_prediction_interval(evaluation, 0.01, 100.0, confidence_level=0.9)
    assert result.price_range_low < 100 * 1.01 < result.price_range_high


def test_drift_detection_flags_mae_worsening() -> None:
    result = assess_drift(
        current_mae_percent=2.0,
        current_brier=0.2,
        current_directional_accuracy_percent=50.0,
        previous_mae_percent=1.0,
        previous_brier=0.18,
        previous_directional_accuracy_percent=55.0,
    )
    assert result.available is True
    assert result.drifted is True


def test_volatility_model_returns_positive_forecast() -> None:
    close = np.linspace(100, 120, 60) + np.sin(np.linspace(0, 8, 60))
    result = forecast_volatility(close)
    assert result.forecast_volatility_percent >= 0
    assert result.risk_scalar >= 0.5
