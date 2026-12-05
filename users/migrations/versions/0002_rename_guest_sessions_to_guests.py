from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.rename_table("guest_sessions", "guests")
    op.alter_column("guests", "session_secret_hash", new_column_name="guest_secret_hash")
    op.execute('ALTER TABLE guests RENAME CONSTRAINT pk_guest_sessions TO pk_guests')
    op.execute('ALTER TABLE guests RENAME CONSTRAINT uq_guest_sessions_session_secret_hash TO uq_guests_guest_secret_hash')
    op.execute('ALTER TABLE guests RENAME CONSTRAINT ck_guest_sessions_expires_after_creation TO ck_guests_expires_after_creation')
    op.execute('ALTER INDEX ix_guest_sessions_room_name RENAME TO ix_guests_room_name')
    op.execute('ALTER INDEX ix_guest_sessions_expires_at RENAME TO ix_guests_expires_at')


def downgrade() -> None:
    op.execute('ALTER INDEX ix_guests_expires_at RENAME TO ix_guest_sessions_expires_at')
    op.execute('ALTER INDEX ix_guests_room_name RENAME TO ix_guest_sessions_room_name')
    op.execute('ALTER TABLE guests RENAME CONSTRAINT ck_guests_expires_after_creation TO ck_guest_sessions_expires_after_creation')
    op.execute('ALTER TABLE guests RENAME CONSTRAINT uq_guests_guest_secret_hash TO uq_guest_sessions_session_secret_hash')
    op.execute('ALTER TABLE guests RENAME CONSTRAINT pk_guests TO pk_guest_sessions')
    op.alter_column("guests", "guest_secret_hash", new_column_name="session_secret_hash")
    op.rename_table("guests", "guest_sessions")
