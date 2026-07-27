import numpy as np

from app.services.backtest_service import simulate_backtest
from app.services.forecast_models.base import WalkForwardResult
from app.services.regime_service import detect_regime


def test_detect_regime_high_volatility_gates_forecast() -> None:
    close = np.concatenate(
        [
            np.linspace(100, 110, 40),
            np.array([110, 95, 120, 90, 125, 85, 130, 80, 135, 75, 140]),
        ]
    )
    result = detect_regime(close, window=20)
    assert result.regime == "high_volatility"
    assert result.gates_forecast is True
    assert result.volatility_ratio >= 1.25


def test_detect_regime_insufficient_history() -> None:
    result = detect_regime(np.linspace(100, 105, 10), window=20)
    assert result.regime == "insufficient_data"
    assert result.gates_forecast is False


def test_simulate_backtest_long_when_qualified() -> None:
    evaluation = WalkForwardResult(
        predictions=np.array([0.01, -0.02, 0.03, -0.01]),
        actuals=np.array([0.02, -0.01, 0.01, 0.005]),
    )
    result = simulate_backtest(evaluation, model_qualified=True)
    assert result.trade_count == 2
    assert len(result.equity_curve) == 4
    assert result.strategy_hit_rate_percent == 100.0


def test_simulate_backtest_flat_when_unqualified() -> None:
    evaluation = WalkForwardResult(
        predictions=np.array([0.01, 0.02, 0.03]),
        actuals=np.array([0.02, -0.01, 0.01]),
    )
    result = simulate_backtest(evaluation, model_qualified=False)
    assert result.trade_count == 0
    assert result.strategy_sharpe == 0.0
    assert all(point.strategy_cumulative_percent == 0.0 for point in result.equity_curve)
