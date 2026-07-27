"""Create experiment_runs and Phase 3.1 forecast enrichment fields."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0007"
down_revision: str | None = "0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "experiment_runs",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("symbol", sa.String(length=20), nullable=False),
        sa.Column("model_name", sa.String(length=80), nullable=False),
        sa.Column("model_version", sa.String(length=120), nullable=False),
        sa.Column("params_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("model_mae_percent", sa.Float(), nullable=False),
        sa.Column("baseline_mae_percent", sa.Float(), nullable=False),
        sa.Column("directional_accuracy_percent", sa.Float(), nullable=False),
        sa.Column("brier_score", sa.Float(), nullable=True),
        sa.Column("strategy_sharpe", sa.Float(), nullable=True),
        sa.Column("signal_status", sa.String(length=20), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index("ix_experiment_runs_symbol", "experiment_runs", ["symbol"])
    with op.batch_alter_table("forecast_runs") as batch_op:
        batch_op.add_column(
            sa.Column(
                "regime_calibration_json",
                sa.Text(),
                nullable=False,
                server_default="[]",
            )
        )
        batch_op.add_column(
            sa.Column(
                "context_features_used",
                sa.Boolean(),
                nullable=False,
                server_default=sa.false(),
            )
        )


def downgrade() -> None:
    with op.batch_alter_table("forecast_runs") as batch_op:
        batch_op.drop_column("context_features_used")
        batch_op.drop_column("regime_calibration_json")
    op.drop_index("ix_experiment_runs_symbol", table_name="experiment_runs")
    op.drop_table("experiment_runs")
