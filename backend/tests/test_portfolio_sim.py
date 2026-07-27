import numpy as np

from app.services.portfolio_sim_service import simulate_watchlist_portfolio


def test_portfolio_sim_applies_costs_and_weights() -> None:
    returns = {
        "AAA": np.asarray([0.01, -0.005, 0.02, 0.0]),
        "BBB": np.asarray([0.0, 0.01, -0.01, 0.015]),
    }
    signals = {
        "AAA": np.asarray([1.0, 1.0, 0.0, 1.0]),
        "BBB": np.asarray([0.0, 1.0, 1.0, 1.0]),
    }
    result = simulate_watchlist_portfolio(
        returns, signals, transaction_cost_bps=10.0, max_weight=0.5
    )
    assert result.trade_count >= 1
    assert result.cost_drag_percent > 0
    assert len(result.equity_curve) == 4


def test_portfolio_sim_empty() -> None:
    result = simulate_watchlist_portfolio({}, {})
    assert result.final_return_percent == 0
    assert result.equity_curve == ()
