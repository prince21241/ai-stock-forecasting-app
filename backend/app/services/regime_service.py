from dataclasses import dataclass
from typing import Literal

import numpy as np

RegimeKind = Literal["insufficient_data", "high_volatility", "low_volatility", "normal"]


@dataclass(frozen=True)
class RegimeResult:
    regime: RegimeKind
    label: str
    current_volatility_percent: float
    median_volatility_percent: float
    volatility_ratio: float
    gates_forecast: bool


def detect_regime(close: np.ndarray, window: int = 20) -> RegimeResult:
    returns = np.diff(close) / close[:-1]
    if len(returns) < window + 1:
        return RegimeResult(
            regime="insufficient_data",
            label="Insufficient history",
            current_volatility_percent=0.0,
            median_volatility_percent=0.0,
            volatility_ratio=1.0,
            gates_forecast=False,
        )
    rolling_vol = np.array(
        [
            float(np.std(returns[index - window + 1 : index + 1]))
            for index in range(window - 1, len(returns))
        ]
    )
    current_vol = float(rolling_vol[-1])
    median_vol = max(float(np.median(rolling_vol)), 1e-6)
    ratio = current_vol / median_vol
    if ratio >= 1.25:
        regime: RegimeKind = "high_volatility"
        label = "High volatility"
        gates = True
    elif ratio <= 0.8:
        regime = "low_volatility"
        label = "Low volatility"
        gates = False
    else:
        regime = "normal"
        label = "Normal volatility"
        gates = False
    return RegimeResult(
        regime=regime,
        label=label,
        current_volatility_percent=round(current_vol * 100, 3),
        median_volatility_percent=round(median_vol * 100, 3),
        volatility_ratio=round(ratio, 3),
        gates_forecast=gates,
    )
