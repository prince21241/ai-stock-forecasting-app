"""Add Phase 3 ML explanation, conformal, volatility, and drift JSON fields."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("forecast_runs") as batch_op:
        batch_op.add_column(
            sa.Column("feature_importance_json", sa.Text(), nullable=False, server_default="[]")
        )
        batch_op.add_column(sa.Column("conformal_json", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("volatility_model_json", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("drift_json", sa.Text(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("forecast_runs") as batch_op:
        batch_op.drop_column("drift_json")
        batch_op.drop_column("volatility_model_json")
        batch_op.drop_column("conformal_json")
        batch_op.drop_column("feature_importance_json")
