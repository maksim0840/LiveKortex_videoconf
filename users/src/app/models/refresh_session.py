from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


# Модель таблицы для хранения текущих активных refresh-токенов
class RefreshSession(Base):
    __tablename__ = "refresh_sessions"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)

    # Владелец: либо постоянный пользователь, либо гость (2 одновременно быть не может)
    user_id: Mapped[UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True,
    )
    guest_id: Mapped[UUID | None] = mapped_column(
        Uuid, ForeignKey("guests.id", ondelete="CASCADE"), nullable=True, index=True,
    )

    # При обновлении ЗАМЕНЯЕМ хеш
    refresh_token_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False,
    )
    # Время выдачи текущего refresh-токена
    last_refreshed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False,
    )
    # Срок текущего refresh-токена
    refresh_token_expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
    )
    # Максимальный срок действия всей пользовательской сессии (до какого момента можно получать новые токены)
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True,
    )
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        # Владелец либо постоянный пользователь либо временный гость
        CheckConstraint(
            "(user_id IS NOT NULL AND guest_id IS NULL) OR "
            "(user_id IS NULL AND guest_id IS NOT NULL)",
            name="exactly_one_owner",
        ),
        # Проверка корректности сроков токенов
        CheckConstraint("expires_at > created_at", name="expires_after_creation"),
        CheckConstraint(
            "refresh_token_expires_at > created_at AND refresh_token_expires_at <= expires_at",
            name="refresh_expiry_within_session",
        ),
    )
