from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class DriftAssessment:
    available: bool
    drifted: bool
    mae_delta_percent: float | None
    brier_delta: float | None
    directional_accuracy_delta_percent: float | None
    message: str


def assess_drift(
    *,
    current_mae_percent: float,
    current_brier: float | None,
    current_directional_accuracy_percent: float,
    previous_mae_percent: float | None,
    previous_brier: float | None,
    previous_directional_accuracy_percent: float | None,
    mae_worsen_ratio: float = 0.2,
    brier_worsen: float = 0.05,
) -> DriftAssessment:
    if previous_mae_percent is None:
        return DriftAssessment(
            available=False,
            drifted=False,
            mae_delta_percent=None,
            brier_delta=None,
            directional_accuracy_delta_percent=None,
            message="No prior forecast run available for drift comparison.",
        )

    mae_delta = round(current_mae_percent - previous_mae_percent, 3)
    dir_delta = (
        round(
            current_directional_accuracy_percent - previous_directional_accuracy_percent,
            1,
        )
        if previous_directional_accuracy_percent is not None
        else None
    )
    brier_delta = (
        round(current_brier - previous_brier, 4)
        if current_brier is not None and previous_brier is not None
        else None
    )

    mae_drift = previous_mae_percent > 0 and (
        current_mae_percent > previous_mae_percent * (1 + mae_worsen_ratio)
    )
    brier_drift = brier_delta is not None and brier_delta > brier_worsen
    drifted = bool(mae_drift or brier_drift)
    if drifted:
        message = (
            "Model quality drifted versus the previous run; "
            "review before trusting new signals."
        )
    else:
        message = "No material drift versus the previous forecast run."
    return DriftAssessment(
        available=True,
        drifted=drifted,
        mae_delta_percent=mae_delta,
        brier_delta=brier_delta,
        directional_accuracy_delta_percent=dir_delta,
        message=message,
    )


def blend_predictions(
    predictions: list[np.ndarray],
    maes: list[float],
) -> np.ndarray:
    if not predictions:
        return np.asarray([], dtype=float)
    weights = np.asarray([1.0 / max(mae, 1e-6) for mae in maes], dtype=float)
    weights = weights / weights.sum()
    stacked = np.column_stack(predictions)
    return stacked @ weights
