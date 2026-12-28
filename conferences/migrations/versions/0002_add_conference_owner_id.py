# Добавление обязательного владельца конференции

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("conferences", sa.Column("owner_id", sa.Uuid(), nullable=False))


def downgrade() -> None:
    op.drop_column("conferences", "owner_id")
