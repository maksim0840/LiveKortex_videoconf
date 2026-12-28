# Создание таблицы конференций и уникального индекса short_id для активных конференций

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "conferences",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("short_id", sa.String(10), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("short_id ~ '^[0-9]{10}$'", name=op.f("ck_conferences_short_id_format")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_conferences")),
    )
    op.create_index(
        "uq_conferences_active_short_id", "conferences", ["short_id"],
        unique=True, postgresql_where=sa.text("is_active IS true"),
    )


def downgrade() -> None:
    op.drop_index("uq_conferences_active_short_id", table_name="conferences")
    op.drop_table("conferences")
