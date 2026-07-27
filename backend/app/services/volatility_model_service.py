from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class VolatilityForecast:
    method: str
    ewma_volatility_percent: float
    realized_volatility_percent: float
    forecast_volatility_percent: float
    risk_scalar: float


def forecast_volatility(
    close: np.ndarray,
    *,
    span: int = 20,
    lam: float = 0.94,
) -> VolatilityForecast:
    returns = np.diff(close) / close[:-1]
    if len(returns) < 2:
        return VolatilityForecast(
            method="ewma",
            ewma_volatility_percent=0.0,
            realized_volatility_percent=0.0,
            forecast_volatility_percent=0.0,
            risk_scalar=1.0,
        )

    realized = float(np.std(returns[-span:])) if len(returns) >= span else float(np.std(returns))
    variance = float(returns[0] ** 2)
    for value in returns[1:]:
        variance = lam * variance + (1 - lam) * float(value**2)
    ewma = float(np.sqrt(max(variance, 0.0)))
    # Simple GARCH(1,1)-like one-step forecast using EWMA variance as proxy
    forecast = ewma
    median = max(float(np.median(np.abs(returns))), 1e-6)
    risk_scalar = min(max(forecast / median, 0.5), 2.5)
    return VolatilityForecast(
        method="ewma_garch_proxy",
        ewma_volatility_percent=round(ewma * 100, 3),
        realized_volatility_percent=round(realized * 100, 3),
        forecast_volatility_percent=round(forecast * 100, 3),
        risk_scalar=round(risk_scalar, 3),
    )
