from dataclasses import dataclass

import numpy as np

from app.services.forecast_models.base import WalkForwardResult

STRATEGY_RETURN_THRESHOLD = 0.0
TRADING_DAYS_PER_YEAR = 252


@dataclass(frozen=True)
class EquityPoint:
    step: int
    strategy_cumulative_percent: float
    buy_hold_cumulative_percent: float


@dataclass(frozen=True)
class BacktestResult:
    strategy_sharpe: float
    buy_hold_sharpe: float
    strategy_max_drawdown_percent: float
    buy_hold_max_drawdown_percent: float
    strategy_hit_rate_percent: float
    buy_hold_hit_rate_percent: float
    trade_count: int
    equity_curve: tuple[EquityPoint, ...]
    beats_buy_and_hold: bool


def _sharpe(returns: np.ndarray) -> float:
    if len(returns) < 2:
        return 0.0
    std = float(np.std(returns))
    if std == 0:
        return 0.0
    return float(np.mean(returns) / std * np.sqrt(TRADING_DAYS_PER_YEAR))


def _max_drawdown(cumulative: np.ndarray) -> float:
    if len(cumulative) == 0:
        return 0.0
    peaks = np.maximum.accumulate(cumulative)
    drawdowns = cumulative - peaks
    return float(np.min(drawdowns) * 100)


def _hit_rate(returns: np.ndarray) -> float:
    if len(returns) == 0:
        return 0.0
    return float(np.mean(returns > 0) * 100)


def simulate_backtest(
    evaluation: WalkForwardResult,
    *,
    model_qualified: bool,
    return_threshold: float = STRATEGY_RETURN_THRESHOLD,
) -> BacktestResult:
    predictions = evaluation.predictions
    actuals = evaluation.actuals
    if model_qualified:
        positions = np.where(predictions > return_threshold, 1.0, 0.0)
    else:
        positions = np.zeros_like(predictions)
    strategy_returns = positions * actuals
    buy_hold_returns = actuals
    strategy_cumulative = np.cumsum(strategy_returns)
    buy_hold_cumulative = np.cumsum(buy_hold_returns)
    active_returns = strategy_returns[positions > 0]
    equity_curve = tuple(
        EquityPoint(
            step=index + 1,
            strategy_cumulative_percent=round(float(strategy_cumulative[index] * 100), 3),
            buy_hold_cumulative_percent=round(float(buy_hold_cumulative[index] * 100), 3),
        )
        for index in range(len(actuals))
    )
    return BacktestResult(
        strategy_sharpe=round(_sharpe(strategy_returns), 3),
        buy_hold_sharpe=round(_sharpe(buy_hold_returns), 3),
        strategy_max_drawdown_percent=round(_max_drawdown(strategy_cumulative), 3),
        buy_hold_max_drawdown_percent=round(_max_drawdown(buy_hold_cumulative), 3),
        strategy_hit_rate_percent=round(_hit_rate(active_returns), 1),
        buy_hold_hit_rate_percent=round(_hit_rate(buy_hold_returns), 1),
        trade_count=int(positions.sum()),
        equity_curve=equity_curve,
        beats_buy_and_hold=float(strategy_cumulative[-1]) > float(buy_hold_cumulative[-1]),
    )
