from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("conferences", sa.Column("started_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("conferences", sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("conferences", sa.Column("manual_start", sa.Boolean(), server_default=sa.false(), nullable=False))
    op.add_column("conferences", sa.Column("manual_end", sa.Boolean(), server_default=sa.false(), nullable=False))
    op.add_column("conferences", sa.Column("started_by_id", sa.Uuid(), nullable=True))
    op.add_column("conferences", sa.Column("ended_by_id", sa.Uuid(), nullable=True))


def downgrade() -> None:
    op.drop_column("conferences", "ended_by_id")
    op.drop_column("conferences", "started_by_id")
    op.drop_column("conferences", "manual_end")
    op.drop_column("conferences", "manual_start")
    op.drop_column("conferences", "ended_at")
    op.drop_column("conferences", "started_at")
