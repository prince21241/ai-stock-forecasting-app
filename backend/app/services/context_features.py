from dataclasses import dataclass
from datetime import date

import numpy as np


@dataclass(frozen=True)
class ContextSeries:
    spy_close: dict[date, float]
    qqq_close: dict[date, float]
    vix_close: dict[date, float]
    treasury_10y: dict[date, float]
    earnings_dates: tuple[date, ...]
    options_iv: dict[date, float]


def empty_context() -> ContextSeries:
    return ContextSeries({}, {}, {}, {}, (), {})


def _rel_return(
    symbol_close: float,
    symbol_past: float | None,
    bench_close: float | None,
    bench_past: float | None,
) -> float:
    if not symbol_past or not bench_close or not bench_past or symbol_past <= 0 or bench_past <= 0:
        return 0.0
    return (symbol_close / symbol_past - 1.0) - (bench_close / bench_past - 1.0)


def _lookup_past(
    series: dict[date, float], dates: list[date], index: int, lookback: int
) -> float | None:
    target_index = index - lookback
    if target_index < 0:
        return None
    return series.get(dates[target_index])


def context_features_for_date(
    trading_date: date,
    dates: list[date],
    index: int,
    close: np.ndarray,
    context: ContextSeries,
) -> list[float]:
    spy = context.spy_close.get(trading_date)
    qqq = context.qqq_close.get(trading_date)
    vix = context.vix_close.get(trading_date)
    treasury = context.treasury_10y.get(trading_date)
    spy_5 = _lookup_past(context.spy_close, dates, index, 5)
    spy_20 = _lookup_past(context.spy_close, dates, index, 20)
    qqq_5 = _lookup_past(context.qqq_close, dates, index, 5)
    vix_5 = _lookup_past(context.vix_close, dates, index, 5)
    treasury_20 = _lookup_past(context.treasury_10y, dates, index, 20)

    symbol_5 = float(close[index - 5]) if index >= 5 else None
    symbol_20 = float(close[index - 20]) if index >= 20 else None
    current = float(close[index])

    days_to_earnings = 0.0
    if context.earnings_dates:
        future = [item for item in context.earnings_dates if item >= trading_date]
        if future:
            days_to_earnings = float((future[0] - trading_date).days)
        else:
            days_to_earnings = float((trading_date - context.earnings_dates[-1]).days) * -1.0

    treasury_change = 0.0
    if treasury is not None and treasury_20 is not None:
        treasury_change = float(treasury) - float(treasury_20)

    return [
        _rel_return(current, symbol_5, spy, spy_5),
        _rel_return(current, symbol_20, spy, spy_20),
        _rel_return(current, symbol_5, qqq, qqq_5),
        float(vix or 0.0) / 100.0,
        ((float(vix) / float(vix_5) - 1.0) if vix and vix_5 else 0.0),
        treasury_change,
        days_to_earnings / 365.0,
        float(context.options_iv.get(trading_date, 0.0)),
    ]
