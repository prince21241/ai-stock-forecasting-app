from app.services.forecast_models.advanced import EnsembleForecastModel
from app.services.forecast_models.baselines import (
    MeanForecastModel,
    PersistenceForecastModel,
    SeasonalNaiveForecastModel,
)
from app.services.forecast_models.lightgbm_model import LightGBMForecastModel
from app.services.forecast_models.ridge import RidgeForecastModel

DEFAULT_MODELS = (
    RidgeForecastModel(),
    LightGBMForecastModel(),
    EnsembleForecastModel(),
    PersistenceForecastModel(),
    MeanForecastModel(),
    SeasonalNaiveForecastModel(),
)
