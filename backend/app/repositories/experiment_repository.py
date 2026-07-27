import json

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.experiment_run import ExperimentRun
from app.schemas.forecast import ExperimentRunRead


class ExperimentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def save(
        self,
        *,
        symbol: str,
        model_name: str,
        model_version: str,
        params: dict,
        model_mae_percent: float,
        baseline_mae_percent: float,
        directional_accuracy_percent: float,
        brier_score: float | None,
        strategy_sharpe: float | None,
        signal_status: str,
    ) -> ExperimentRun:
        run = ExperimentRun(
            symbol=symbol,
            model_name=model_name,
            model_version=model_version,
            params_json=json.dumps(params),
            model_mae_percent=model_mae_percent,
            baseline_mae_percent=baseline_mae_percent,
            directional_accuracy_percent=directional_accuracy_percent,
            brier_score=brier_score,
            strategy_sharpe=strategy_sharpe,
            signal_status=signal_status,
        )
        self.session.add(run)
        await self.session.commit()
        await self.session.refresh(run)
        return run

    async def list_recent(self, limit: int = 50, symbol: str | None = None) -> list[ExperimentRun]:
        stmt = select(ExperimentRun).order_by(
            ExperimentRun.created_at.desc(), ExperimentRun.id.desc()
        )
        if symbol:
            stmt = stmt.where(ExperimentRun.symbol == symbol)
        result = await self.session.scalars(stmt.limit(limit))
        return list(result.all())


def experiment_to_read(run: ExperimentRun) -> ExperimentRunRead:
    return ExperimentRunRead(
        id=run.id,
        symbol=run.symbol,
        model_name=run.model_name,
        model_version=run.model_version,
        params=json.loads(run.params_json or "{}"),
        model_mae_percent=run.model_mae_percent,
        baseline_mae_percent=run.baseline_mae_percent,
        directional_accuracy_percent=run.directional_accuracy_percent,
        brier_score=run.brier_score,
        strategy_sharpe=run.strategy_sharpe,
        signal_status=run.signal_status,
        created_at=run.created_at,
    )
