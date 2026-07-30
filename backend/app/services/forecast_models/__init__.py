from app.services.forecast_models.advanced import EnsembleForecastModel
from app.services.forecast_models.baselines import (
    MeanForecastModel,
    PersistenceForecastModel,
    SeasonalNaiveForecastModel,
)
from app.services.forecast_models.lightgbm_model import LightGBMForecastModel
from app.services.forecast_models.lstm_model import HAS_TORCH, LSTMForecastModel
from app.services.forecast_models.ridge import RidgeForecastModel

_BASE_MODELS = (
    RidgeForecastModel(),
    LightGBMForecastModel(),
    EnsembleForecastModel(),
    PersistenceForecastModel(),
    MeanForecastModel(),
    SeasonalNaiveForecastModel(),
)


def build_default_models(*, enable_lstm: bool = True) -> tuple:
    if enable_lstm and HAS_TORCH:
        return (*_BASE_MODELS, LSTMForecastModel())
    return _BASE_MODELS


DEFAULT_MODELS = build_default_models()
