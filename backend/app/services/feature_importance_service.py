from dataclasses import dataclass

import numpy as np

from app.services.forecast_feature_names import feature_names


@dataclass(frozen=True)
class FeatureImportanceItem:
    name: str
    importance: float
    rank: int


def importance_from_ridge(
    coefficients: np.ndarray,
    include_sentiment: bool,
    include_context: bool = False,
) -> list[FeatureImportanceItem]:
    # coefficients[0] is intercept
    values = np.abs(np.asarray(coefficients[1:], dtype=float))
    return _rank(values, include_sentiment, include_context)


def importance_from_lightgbm(
    importances: np.ndarray,
    include_sentiment: bool,
    include_context: bool = False,
) -> list[FeatureImportanceItem]:
    values = np.asarray(importances, dtype=float)
    return _rank(values, include_sentiment, include_context)


def importance_from_generic(
    values: np.ndarray,
    include_sentiment: bool,
    include_context: bool = False,
) -> list[FeatureImportanceItem]:
    return _rank(
        np.abs(np.asarray(values, dtype=float)),
        include_sentiment,
        include_context,
    )


def _rank(
    values: np.ndarray,
    include_sentiment: bool,
    include_context: bool = False,
) -> list[FeatureImportanceItem]:
    names = feature_names(include_sentiment, include_context)
    if len(values) != len(names):
        names = [f"feature_{index}" for index in range(len(values))]
    total = float(np.sum(values))
    normalized = values / total if total > 0 else np.zeros_like(values)
    order = np.argsort(normalized)[::-1]
    return [
        FeatureImportanceItem(
            name=names[index],
            importance=round(float(normalized[index]), 4),
            rank=rank + 1,
        )
        for rank, index in enumerate(order)
    ]
