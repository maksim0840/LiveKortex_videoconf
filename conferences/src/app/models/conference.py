from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import Boolean, CheckConstraint, DateTime, Index, String, Text, Uuid, false, func, true
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


# Описание таблицы информации о конференциях
class Conference(Base):
    __tablename__ = "conferences"
    __mapper_args__ = {"eager_defaults": True}

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    owner_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    # Короткий id для быстрого подключения и удобной работы пользователя с конференцикй
    short_id: Mapped[str] = mapped_column(String(10), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", server_default="", nullable=False)

    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default=true(), nullable=False,
    )

    # Информация о начале и заврешии конференции
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    manual_start: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false(), nullable=False)
    manual_end: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false(), nullable=False)
    started_by_id: Mapped[UUID | None] = mapped_column(Uuid, nullable=True)
    ended_by_id: Mapped[UUID | None] = mapped_column(Uuid, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False,
    )

    __table_args__ = (
        CheckConstraint("short_id ~ '^[0-9]{10}$'", name="short_id_format"),
        Index( # частичный уникальный индекс (short_id уникален для всех записей с is_active=True)
            "uq_conferences_active_short_id", short_id,
            unique=True, postgresql_where=is_active.is_(True),
        ),
    )
