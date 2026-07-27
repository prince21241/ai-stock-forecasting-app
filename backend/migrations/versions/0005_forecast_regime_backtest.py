"""Add regime and strategy backtest JSON fields to forecast runs."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("forecast_runs") as batch_op:
        batch_op.add_column(sa.Column("regime_json", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("backtest_json", sa.Text(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("forecast_runs") as batch_op:
        batch_op.drop_column("backtest_json")
        batch_op.drop_column("regime_json")
