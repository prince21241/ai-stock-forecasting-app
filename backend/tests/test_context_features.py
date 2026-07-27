from datetime import date

import numpy as np

from app.services.context_features import ContextSeries, context_features_for_date
from app.services.forecast_features import build_feature_set, feature_count


def test_context_features_include_relative_strength() -> None:
    dates = [date(2024, 1, i) for i in range(1, 26)]
    close = np.linspace(100, 110, 25)
    context = ContextSeries(
        spy_close={day: 400 + index for index, day in enumerate(dates)},
        qqq_close={day: 300 + index * 0.5 for index, day in enumerate(dates)},
        vix_close={day: 15.0 + (index % 3) for index, day in enumerate(dates)},
        treasury_10y={day: 4.0 + index * 0.01 for index, day in enumerate(dates)},
        earnings_dates=(date(2024, 2, 1),),
        options_iv={},
    )
    features = context_features_for_date(dates[20], dates, 20, close, context)
    assert len(features) == 8
    assert features[3] > 0  # VIX level scaled


def test_build_feature_set_with_context_and_targets() -> None:
    dates = [date(2024, 1, 1) + __import__("datetime").timedelta(days=i) for i in range(80)]
    close = np.cumsum(np.ones(80)) + 100
    high = close + 1
    low = close - 1
    volume = np.full(80, 1_000_000.0)
    context = ContextSeries(
        spy_close={day: float(100 + i) for i, day in enumerate(dates)},
        qqq_close={},
        vix_close={day: 18.0 for day in dates},
        treasury_10y={day: 4.2 for day in dates},
        earnings_dates=(dates[50],),
        options_iv={},
    )
    dataset = build_feature_set(
        close,
        high,
        low,
        volume,
        dates,
        include_context=True,
        context=context,
        target_mode="risk_adjusted",
    )
    assert dataset.values.shape[1] == feature_count(False, True)
    assert len(dataset.targets) > 0

    drawdown = build_feature_set(
        close, high, low, volume, dates, target_mode="max_drawdown_5d"
    )
    assert float(np.max(drawdown.targets)) <= 0.0
