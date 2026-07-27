from dataclasses import dataclass

import numpy as np

from app.services.forecast_models.lightgbm_model import LightGBMForecastModel
from app.services.forecast_models.ridge import RidgeForecastModel, RidgeModelState
from app.services.regime_service import detect_regime


@dataclass(frozen=True)
class RegimeModelBundle:
    models: dict[str, RidgeModelState]
    fallback: RidgeModelState


class RegimeConditionalRidgeModel:
    """Fits separate ridge models by historical volatility regime."""

    name = "regime_conditional_ridge_v1"

    def __init__(self, close: np.ndarray | None = None) -> None:
        self.close = close
        self._ridge = RidgeForecastModel()

    def with_close(self, close: np.ndarray) -> "RegimeConditionalRidgeModel":
        return RegimeConditionalRidgeModel(close=close)

    def fit(self, features: np.ndarray, targets: np.ndarray) -> RegimeModelBundle:
        fallback = self._ridge.fit(features, targets)
        if self.close is None or len(self.close) < 40:
            return RegimeModelBundle(models={"normal": fallback}, fallback=fallback)

        # Align regimes to the trailing portion of the close series used by features.
        regimes: list[str] = []
        start = max(21, len(self.close) - len(targets))
        for index in range(start, len(self.close)):
            regime = detect_regime(self.close[: index + 1]).regime
            regimes.append(regime if regime != "insufficient_data" else "normal")
        if len(regimes) != len(targets):
            regimes = ["normal"] * len(targets)

        models: dict[str, RidgeModelState] = {}
        for regime_name in ("low_volatility", "normal", "high_volatility"):
            mask = np.asarray([item == regime_name for item in regimes])
            if int(mask.sum()) < 20:
                continue
            models[regime_name] = self._ridge.fit(features[mask], targets[mask])
        if not models:
            models = {"normal": fallback}
        return RegimeModelBundle(models=models, fallback=fallback)

    def predict(self, model: RegimeModelBundle, row: np.ndarray) -> float:
        regime = "normal"
        if self.close is not None:
            regime = detect_regime(self.close).regime
            if regime == "insufficient_data":
                regime = "normal"
        state = model.models.get(regime, model.fallback)
        return self._ridge.predict(state, row)


@dataclass(frozen=True)
class EnsembleState:
    ridge_state: object
    lightgbm_state: object
    ridge_weight: float
    lightgbm_weight: float


class EnsembleForecastModel:
    """Blends ridge and LightGBM with inverse-MAE style fixed weights."""

    name = "ensemble_ridge_lgbm_v1"

    def __init__(self, ridge_weight: float = 0.4, lightgbm_weight: float = 0.6) -> None:
        self.ridge = RidgeForecastModel()
        self.lightgbm = LightGBMForecastModel()
        total = ridge_weight + lightgbm_weight
        self.ridge_weight = ridge_weight / total
        self.lightgbm_weight = lightgbm_weight / total

    def fit(self, features: np.ndarray, targets: np.ndarray) -> EnsembleState:
        return EnsembleState(
            ridge_state=self.ridge.fit(features, targets),
            lightgbm_state=self.lightgbm.fit(features, targets),
            ridge_weight=self.ridge_weight,
            lightgbm_weight=self.lightgbm_weight,
        )

    def predict(self, model: EnsembleState, row: np.ndarray) -> float:
        ridge_pred = self.ridge.predict(model.ridge_state, row)
        lgbm_pred = self.lightgbm.predict(model.lightgbm_state, row)
        return float(model.ridge_weight * ridge_pred + model.lightgbm_weight * lgbm_pred)
