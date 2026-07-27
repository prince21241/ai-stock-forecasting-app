from datetime import datetime

from sqlalchemy import BigInteger, DateTime, Float, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ExperimentRun(Base):
    __tablename__ = "experiment_runs"

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True
    )
    symbol: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    model_name: Mapped[str] = mapped_column(String(80), nullable=False)
    model_version: Mapped[str] = mapped_column(String(120), nullable=False)
    params_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    model_mae_percent: Mapped[float] = mapped_column(Float, nullable=False)
    baseline_mae_percent: Mapped[float] = mapped_column(Float, nullable=False)
    directional_accuracy_percent: Mapped[float] = mapped_column(Float, nullable=False)
    brier_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    strategy_sharpe: Mapped[float | None] = mapped_column(Float, nullable=True)
    signal_status: Mapped[str] = mapped_column(String(20), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
