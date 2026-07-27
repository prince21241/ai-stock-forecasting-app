from dataclasses import dataclass

import numpy as np

from app.services.forecast_models.base import WalkForwardResult


@dataclass(frozen=True)
class ConformalInterval:
    method: str
    confidence_level: float
    residual_quantile: float
    predicted_return_low: float
    predicted_return_high: float
    price_range_low: float
    price_range_high: float


def conformal_prediction_interval(
    evaluation: WalkForwardResult,
    predicted_return: float,
    latest_close: float,
    *,
    confidence_level: float = 0.9,
) -> ConformalInterval:
    """Split-conformal style interval from walk-forward absolute residuals."""
    residuals = np.abs(evaluation.errors)
    if len(residuals) == 0:
        width = 0.0
    else:
        n = len(residuals)
        alpha = 1.0 - confidence_level
        # Finite-sample conformal quantile index
        rank = int(np.ceil((n + 1) * (1 - alpha))) - 1
        rank = min(max(rank, 0), n - 1)
        ordered = np.sort(residuals)
        width = float(ordered[rank])

    low_return = predicted_return - width
    high_return = predicted_return + width
    return ConformalInterval(
        method="walk_forward_absolute_residual",
        confidence_level=confidence_level,
        residual_quantile=round(width, 6),
        predicted_return_low=round(low_return, 6),
        predicted_return_high=round(high_return, 6),
        price_range_low=round(max(latest_close * (1 + low_return), 0.0001), 4),
        price_range_high=round(latest_close * (1 + high_return), 4),
    )
