from datetime import datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import User


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    # Получаем пользователя по id
    # с возможностью блокировки записи на обновление
    async def get_by_id(self, user_id: UUID, *, for_update: bool = False) -> User | None:
        return await self.session.get(
            User, user_id, populate_existing=for_update,
            with_for_update=True if for_update else None,
        )

    # Получаем пользователя по нижнему регистру почты email
    # с возможностью блокировки записи на обновление
    async def get_by_email(self, email: str, *, for_update: bool = False) -> User | None:
        statement = select(User).where(func.lower(User.email) == func.lower(email))
        if for_update:
            statement = statement.with_for_update()
        return await self.session.scalar(statement.execution_options(populate_existing=for_update))

    # Добавляем пользователя, отправляем изменения в базу для проверки
    # не фиксируем измнения комитом: требуется commit/rollback после выполнения
    async def add(self, user: User) -> User:
        self.session.add(user)
        await self.session.flush()
        return user

    # Устанавливаем секрет 2fa
    # не фиксируем измнения комитом: требуется commit/rollback после выполнения
    async def set_totp_pending(self, user: User, encrypted_secret: str) -> None:
        user.totp_secret_encrypted = encrypted_secret
        user.totp_confirmed_at = None
        user.totp_last_used_step = None
        user.two_factor_enabled = False
        await self.session.flush()

    # Подтверждаем первоначальное владение секретом при помощи кода
    # не фиксируем измнения комитом: требуется commit/rollback после выполнения
    async def confirm_totp(self, user: User, *, confirmed_at: datetime, step: int) -> None:
        user.totp_confirmed_at = confirmed_at
        user.totp_last_used_step = step
        user.two_factor_enabled = True
        await self.session.flush()

    # Фиксируем последний 30-ти секундный промежуток. на котором пользователь подтвердил 2fa
    # не фиксируем измнения комитом: требуется commit/rollback после выполнения
    async def record_totp_step(self, user: User, step: int) -> None:
        user.totp_last_used_step = step
        await self.session.flush()

    # Отключаем 2fa
    # не фиксируем измнения комитом: требуется commit/rollback после выполнения
    async def clear_totp(self, user: User) -> None:
        user.two_factor_enabled = False
        user.totp_secret_encrypted = None
        user.totp_confirmed_at = None
        user.totp_last_used_step = None
        await self.session.flush()
