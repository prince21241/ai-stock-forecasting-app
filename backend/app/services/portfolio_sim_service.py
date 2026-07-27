from dataclasses import dataclass

import numpy as np

from app.services.forecast_models.base import WalkForwardResult


@dataclass(frozen=True)
class PortfolioPoint:
    step: int
    equity_percent: float
    cash_weight: float
    invested_weight: float


@dataclass(frozen=True)
class PortfolioSimResult:
    final_return_percent: float
    max_drawdown_percent: float
    sharpe: float
    turnover: float
    trade_count: int
    cost_drag_percent: float
    equity_curve: tuple[PortfolioPoint, ...]


def simulate_watchlist_portfolio(
    symbol_returns: dict[str, np.ndarray],
    symbol_signals: dict[str, np.ndarray],
    *,
    transaction_cost_bps: float = 5.0,
    max_weight: float = 0.25,
) -> PortfolioSimResult:
    """Equal-weight long-only allocation across positive signals with costs."""
    if not symbol_returns:
        return PortfolioSimResult(0.0, 0.0, 0.0, 0.0, 0, 0.0, ())

    length = min(len(values) for values in symbol_returns.values())
    if length == 0:
        return PortfolioSimResult(0.0, 0.0, 0.0, 0.0, 0, 0.0, ())

    symbols = sorted(symbol_returns)
    cost = transaction_cost_bps / 10_000.0
    previous_weights = {symbol: 0.0 for symbol in symbols}
    equity = 1.0
    peak = 1.0
    max_dd = 0.0
    port_returns: list[float] = []
    curve: list[PortfolioPoint] = []
    trade_count = 0
    turnover_total = 0.0
    cost_drag = 0.0

    for step in range(length):
        raw_scores = {
            symbol: float(symbol_signals[symbol][step])
            if step < len(symbol_signals[symbol]) and symbol_signals[symbol][step] > 0
            else 0.0
            for symbol in symbols
        }
        active = [symbol for symbol, score in raw_scores.items() if score > 0]
        weights = {symbol: 0.0 for symbol in symbols}
        if active:
            base = min(1.0 / len(active), max_weight)
            for symbol in active:
                weights[symbol] = base
            invested = sum(weights.values())
            if invested > 1.0:
                scale = 1.0 / invested
                weights = {symbol: value * scale for symbol, value in weights.items()}

        turnover = 0.5 * sum(
            abs(weights[symbol] - previous_weights[symbol]) for symbol in symbols
        )
        step_cost = turnover * cost
        cost_drag += step_cost
        turnover_total += turnover
        if turnover > 1e-12:
            trade_count += 1

        gross = sum(
            weights[symbol] * float(symbol_returns[symbol][step]) for symbol in symbols
        )
        net = gross - step_cost
        equity *= 1.0 + net
        peak = max(peak, equity)
        max_dd = min(max_dd, equity / peak - 1.0)
        port_returns.append(net)
        invested_weight = sum(weights.values())
        curve.append(
            PortfolioPoint(
                step=step + 1,
                equity_percent=round((equity - 1.0) * 100, 3),
                cash_weight=round(1.0 - invested_weight, 4),
                invested_weight=round(invested_weight, 4),
            )
        )
        previous_weights = weights

    returns = np.asarray(port_returns, dtype=float)
    sharpe = 0.0
    if len(returns) > 1 and float(np.std(returns)) > 0:
        sharpe = float(np.mean(returns) / np.std(returns) * np.sqrt(252))
    return PortfolioSimResult(
        final_return_percent=round((equity - 1.0) * 100, 3),
        max_drawdown_percent=round(max_dd * 100, 3),
        sharpe=round(sharpe, 3),
        turnover=round(turnover_total / max(length, 1), 4),
        trade_count=trade_count,
        cost_drag_percent=round(cost_drag * 100, 3),
        equity_curve=tuple(curve),
    )


def align_walk_forward_regimes(
    close: np.ndarray,
    evaluation: WalkForwardResult,
    detect_regime_fn,
) -> list[str]:
    """Best-effort regime labels for the trailing walk-forward window."""
    labels: list[str] = []
    start = max(21, len(close) - len(evaluation.actuals))
    for index in range(start, len(close)):
        regime = detect_regime_fn(close[: index + 1]).regime
        labels.append(regime if regime != "insufficient_data" else "normal")
    if len(labels) != len(evaluation.actuals):
        return ["normal"] * len(evaluation.actuals)
    return labels
