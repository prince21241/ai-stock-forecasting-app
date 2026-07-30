"""Seven-day open/close path forecasting (educational multi-horizon OHLC path)."""

from dataclasses import dataclass

import numpy as np
from sklearn.linear_model import Ridge


@dataclass(frozen=True)
class PathPoint:
    day: int
    predicted_open: float
    predicted_close: float
    predicted_open_return_percent: float
    predicted_close_return_percent: float


@dataclass(frozen=True)
class SevenDayPathResult:
    points: tuple[PathPoint, ...]
    method: str
    model_mae_percent: float
    baseline_mae_percent: float


def _window_features(
    close: np.ndarray, open_: np.ndarray, volume: np.ndarray, index: int
) -> list[float]:
    returns = np.diff(close[index - 20 : index + 1]) / close[index - 20 : index]
    return [
        returns[-1],
        close[index] / close[index - 5] - 1,
        close[index] / close[index - 20] - 1,
        float(np.std(returns[-5:])),
        float(np.std(returns)),
        open_[index] / close[index - 1] - 1 if index > 0 else 0.0,
        volume[index] / float(np.mean(volume[index - 20 : index + 1])) - 1,
    ]


def forecast_seven_day_path(
    close: np.ndarray,
    open_: np.ndarray,
    volume: np.ndarray,
    *,
    horizon: int = 7,
    minimum_training_rows: int = 60,
) -> SevenDayPathResult:
    if len(close) < minimum_training_rows + horizon + 25:
        return SevenDayPathResult((), "insufficient_data", 0.0, 0.0)

    feature_rows: list[list[float]] = []
    close_targets: list[list[float]] = []
    open_targets: list[list[float]] = []
    for index in range(20, len(close) - horizon):
        feature_rows.append(_window_features(close, open_, volume, index))
        close_targets.append(
            [float(close[index + day] / close[index] - 1) for day in range(1, horizon + 1)]
        )
        open_targets.append(
            [float(open_[index + day] / close[index] - 1) for day in range(1, horizon + 1)]
        )

    features = np.asarray(feature_rows, dtype=float)
    close_y = np.asarray(close_targets, dtype=float)
    open_y = np.asarray(open_targets, dtype=float)
    train_end = max(minimum_training_rows, len(features) - 20)
    if train_end >= len(features):
        return SevenDayPathResult((), "insufficient_data", 0.0, 0.0)

    close_model = Ridge(alpha=1.0).fit(features[:train_end], close_y[:train_end])
    open_model = Ridge(alpha=1.0).fit(features[:train_end], open_y[:train_end])
    close_pred = close_model.predict(features[train_end:])
    close_mae = float(np.mean(np.abs(close_pred - close_y[train_end:])))
    baseline_mae = float(np.mean(np.abs(close_y[train_end:])))

    latest = np.asarray([_window_features(close, open_, volume, len(close) - 1)], dtype=float)
    close_returns = close_model.predict(latest)[0]
    open_returns = open_model.predict(latest)[0]
    latest_close = float(close[-1])
    points = [
        PathPoint(
            day=day,
            predicted_open=round(latest_close * (1 + float(open_returns[day - 1])), 4),
            predicted_close=round(latest_close * (1 + float(close_returns[day - 1])), 4),
            predicted_open_return_percent=round(float(open_returns[day - 1]) * 100, 3),
            predicted_close_return_percent=round(float(close_returns[day - 1]) * 100, 3),
        )
        for day in range(1, horizon + 1)
    ]
    return SevenDayPathResult(
        tuple(points),
        "ridge_multioutput_7d",
        round(close_mae * 100, 3),
        round(baseline_mae * 100, 3),
    )
