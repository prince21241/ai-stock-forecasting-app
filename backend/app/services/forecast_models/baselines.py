from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class BaselineState:
    value: float


class PersistenceForecastModel:
    """Predict the previous observed target (naive persistence)."""

    name = "persistence_v1"

    def fit(self, features: np.ndarray, targets: np.ndarray) -> BaselineState:
        del features
        return BaselineState(value=float(targets[-1]) if len(targets) else 0.0)

    def predict(self, model: BaselineState, row: np.ndarray) -> float:
        del row
        return model.value


class MeanForecastModel:
    """Predict the expanding-window mean return."""

    name = "historical_mean_v1"

    def fit(self, features: np.ndarray, targets: np.ndarray) -> BaselineState:
        del features
        return BaselineState(value=float(np.mean(targets)) if len(targets) else 0.0)

    def predict(self, model: BaselineState, row: np.ndarray) -> float:
        del row
        return model.value


class SeasonalNaiveForecastModel:
    """Predict the target from five steps ago (weekly seasonal naive)."""

    name = "seasonal_naive_5d_v1"

    def fit(self, features: np.ndarray, targets: np.ndarray) -> BaselineState:
        del features
        if len(targets) >= 5:
            return BaselineState(value=float(targets[-5]))
        return BaselineState(value=float(targets[-1]) if len(targets) else 0.0)

    def predict(self, model: BaselineState, row: np.ndarray) -> float:
        del row
        return model.value


BASELINE_MODELS = (
    PersistenceForecastModel(),
    MeanForecastModel(),
    SeasonalNaiveForecastModel(),
)
