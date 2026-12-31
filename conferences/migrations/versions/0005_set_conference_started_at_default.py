from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.alter_column(
        "conferences", "started_at",
        existing_type=sa.DateTime(timezone=True), server_default=sa.func.now(),
    )
    op.execute("UPDATE conferences SET started_at = created_at WHERE started_at IS NULL")
    op.alter_column(
        "conferences", "started_at",
        existing_type=sa.DateTime(timezone=True), nullable=False,
    )


def downgrade() -> None:
    op.alter_column(
        "conferences", "started_at",
        existing_type=sa.DateTime(timezone=True), nullable=True, server_default=None,
    )
