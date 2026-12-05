from alembic import op
import sqlalchemy as sa

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("totp_secret_encrypted", sa.Text(), nullable=True))
    op.add_column("users", sa.Column("totp_confirmed_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("users", sa.Column("totp_last_used_step", sa.BigInteger(), nullable=True))
    op.create_check_constraint(op.f("ck_users_totp_step_nonnegative"), "users", "totp_last_used_step >= 0")


def downgrade() -> None:
    op.drop_constraint(op.f("ck_users_totp_step_nonnegative"), "users", type_="check")
    op.drop_column("users", "totp_last_used_step")
    op.drop_column("users", "totp_confirmed_at")
    op.drop_column("users", "totp_secret_encrypted")
