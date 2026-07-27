from dataclasses import dataclass
from datetime import date
from typing import Literal

import numpy as np

from app.schemas.news import NewsArticle
from app.services.context_features import ContextSeries, context_features_for_date, empty_context
from app.services.forecast_feature_names import (
    CONTEXT_FEATURE_NAMES,
    PRICE_FEATURE_NAMES,
)
from app.services.sentiment_features import (
    SENTIMENT_FEATURE_COUNT,
    build_daily_sentiment,
    sentiment_features_for_date,
)

PRICE_FEATURE_COUNT = len(PRICE_FEATURE_NAMES)
CONTEXT_FEATURE_COUNT = len(CONTEXT_FEATURE_NAMES)
TargetMode = Literal[
    "return",
    "volatility",
    "risk_adjusted",
    "threshold_hit",
    "max_drawdown_5d",
]


@dataclass(frozen=True)
class FeatureSet:
    values: np.ndarray
    targets: np.ndarray
    trading_dates: tuple[date, ...]


def _price_row(
    close: np.ndarray,
    high: np.ndarray,
    low: np.ndarray,
    volume: np.ndarray,
    index: int,
) -> list[float]:
    returns = np.diff(close[index - 20 : index + 1]) / close[index - 20 : index]
    volume_window = volume[index - 20 : index + 1]
    return [
        returns[-1],
        close[index] / close[index - 5] - 1,
        close[index] / close[index - 20] - 1,
        float(np.std(returns[-5:])),
        float(np.std(returns)),
        close[index] / float(np.mean(close[index - 4 : index + 1])) - 1,
        close[index] / float(np.mean(close[index - 19 : index + 1])) - 1,
        (high[index] - low[index]) / close[index],
        volume[index] / float(np.mean(volume_window)) - 1,
    ]


def _target_value(
    close: np.ndarray,
    index: int,
    horizon_days: int,
    target_mode: TargetMode,
    *,
    threshold: float = 0.01,
) -> float:
    next_return = close[index + 1] / close[index] - 1
    if target_mode == "volatility":
        return abs(next_return)
    if target_mode == "risk_adjusted":
        window = close[max(0, index - 19) : index + 1]
        returns = np.diff(window) / window[:-1]
        vol = float(np.std(returns)) if len(returns) else 1e-6
        return float(next_return / max(vol, 1e-6))
    if target_mode == "threshold_hit":
        forward = close[index + horizon_days] / close[index] - 1
        return 1.0 if forward >= threshold else 0.0
    if target_mode == "max_drawdown_5d":
        future = close[index : index + 6]
        if len(future) < 2:
            return 0.0
        peak = future[0]
        max_dd = 0.0
        for value in future[1:]:
            peak = max(peak, value)
            max_dd = min(max_dd, value / peak - 1.0)
        return float(max_dd)
    return close[index + horizon_days] / close[index] - 1


def _target_offset(horizon_days: int, target_mode: TargetMode) -> int:
    if target_mode in {"volatility", "risk_adjusted"}:
        return 1
    if target_mode == "max_drawdown_5d":
        return 5
    return horizon_days


def build_feature_set(
    close: np.ndarray,
    high: np.ndarray,
    low: np.ndarray,
    volume: np.ndarray,
    record_dates: list[date],
    *,
    horizon_days: int = 1,
    target_mode: TargetMode = "return",
    include_sentiment: bool = False,
    include_context: bool = False,
    articles: list[NewsArticle] | None = None,
    context: ContextSeries | None = None,
) -> FeatureSet:
    target_offset = _target_offset(horizon_days, target_mode)
    daily_sentiment = build_daily_sentiment(articles or []) if include_sentiment else {}
    context_series = context or empty_context()
    rows: list[list[float]] = []
    targets: list[float] = []
    trading_dates: list[date] = []
    for index in range(20, len(close) - target_offset):
        row = _price_row(close, high, low, volume, index)
        if include_sentiment:
            row.extend(sentiment_features_for_date(record_dates[index], daily_sentiment))
        if include_context:
            row.extend(
                context_features_for_date(
                    record_dates[index],
                    record_dates,
                    index,
                    close,
                    context_series,
                )
            )
        rows.append(row)
        targets.append(_target_value(close, index, horizon_days, target_mode))
        trading_dates.append(record_dates[index])
    return FeatureSet(
        np.asarray(rows, dtype=float),
        np.asarray(targets, dtype=float),
        tuple(trading_dates),
    )


def latest_feature_row(
    close: np.ndarray,
    high: np.ndarray,
    low: np.ndarray,
    volume: np.ndarray,
    record_dates: list[date],
    *,
    include_sentiment: bool = False,
    include_context: bool = False,
    articles: list[NewsArticle] | None = None,
    context: ContextSeries | None = None,
) -> np.ndarray:
    extended_close = np.append(close, close[-1])
    extended_high = np.append(high, high[-1])
    extended_low = np.append(low, low[-1])
    extended_volume = np.append(volume, volume[-1])
    extended_dates = record_dates + [record_dates[-1]]
    dataset = build_feature_set(
        extended_close,
        extended_high,
        extended_low,
        extended_volume,
        extended_dates,
        include_sentiment=include_sentiment,
        include_context=include_context,
        articles=articles,
        context=context,
    )
    return dataset.values[-1]


def feature_count(include_sentiment: bool, include_context: bool = False) -> int:
    total = PRICE_FEATURE_COUNT
    if include_sentiment:
        total += SENTIMENT_FEATURE_COUNT
    if include_context:
        total += CONTEXT_FEATURE_COUNT
    return total


def minimum_training_rows(target_count: int, default: int = 60) -> int:
    if target_count < 10:
        return target_count
    return min(default, target_count - 5)
