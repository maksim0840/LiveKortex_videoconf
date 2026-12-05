from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_constraint("uq_guests_guest_secret_hash", "guests", type_="unique")
    op.drop_column("guests", "guest_secret_hash")


def downgrade() -> None:
    raise RuntimeError("Discarded guest secrets cannot be restored; restore a database backup to downgrade")
