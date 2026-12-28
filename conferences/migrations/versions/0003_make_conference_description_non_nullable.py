# Обязательное строковое описание конференции с пустым значением по умолчанию

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.alter_column("conferences", "description", existing_type=sa.Text(), server_default="")
    op.execute("UPDATE conferences SET description = '' WHERE description IS NULL")
    op.alter_column("conferences", "description", existing_type=sa.Text(), nullable=False)


def downgrade() -> None:
    op.alter_column("conferences", "description", existing_type=sa.Text(), nullable=True, server_default=None)
