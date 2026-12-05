from datetime import datetime
from enum import Enum
from uuid import UUID, uuid4

from sqlalchemy import BigInteger, Boolean, CheckConstraint, DateTime, Enum as SAEnum, Index, String, Text, Uuid
from sqlalchemy import false, func, true
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class UserRole(str, Enum):
    USER = "user"
    ADMIN = "admin"


# Описание таблицы постоянных пользователей
class User(Base):
    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    email: Mapped[str] = mapped_column(String(320), nullable=False)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    display_name: Mapped[str] = mapped_column(String(100), nullable=False)

    role: Mapped[UserRole] = mapped_column(
        SAEnum(
            UserRole,
            values_callable=lambda roles: [role.value for role in roles],   # храним значения enum-ов, а не их имена
            native_enum=False,          # колонка храниться в строковом виде
            create_constraint=True,     # проверяем значения на уровне бд
            validate_strings=True,      # проверяем значения перед отправкой в бд
            name="user_role",
        ),
        default=UserRole.USER,
        server_default=UserRole.USER.value,
        nullable=False,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default=true(), nullable=False,
    )
    is_email_verified: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=false(), nullable=False,
    )
    two_factor_enabled: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=false(), nullable=False,
    )

    totp_secret_encrypted: Mapped[str | None] = mapped_column(Text, nullable=True) # секрет
    totp_confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True) # дата самого первого подтверждения когда 2fa (первоначальное подтверждение владением)
    totp_last_used_step: Mapped[int | None] = mapped_column(BigInteger, nullable=True) # номер последнего 30-секундного интервала, для которого была подтверждёна 2fa

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False,
    )
    last_login_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )

    # Email уникален в маленьком регистре
    __table_args__ = (
        Index("uq_users_email_lower", func.lower(email), unique=True),
        CheckConstraint("totp_last_used_step >= 0", name="totp_step_nonnegative"),
    )
