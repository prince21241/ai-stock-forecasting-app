"""Add 7-day path and transfer-learning JSON fields to forecast_runs."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0008"
down_revision: str | None = "0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("forecast_runs") as batch_op:
        batch_op.add_column(
            sa.Column("path_7d_json", sa.Text(), nullable=False, server_default="[]")
        )
        batch_op.add_column(sa.Column("transfer_learning_json", sa.Text(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("forecast_runs") as batch_op:
        batch_op.drop_column("transfer_learning_json")
        batch_op.drop_column("path_7d_json")
