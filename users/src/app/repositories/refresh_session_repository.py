from datetime import datetime
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import RefreshSession


class RefreshSessionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    # Получаем информаци о сессии по id
    # Блокируем запись на обновление, чтобы 2 разные сессии не смогли одновременно изменить refresh токен
    async def get_by_id(self, session_id: UUID, *, for_update: bool = False) -> RefreshSession | None:
        return await self.session.get(
            RefreshSession, session_id, populate_existing=for_update,
            with_for_update=True if for_update else None,
        )

    # Получаем информацию о сессии пользователя по его refresh токену
    # Блокируем запись на обновление, чтобы 2 разные сессии не смогли одновременно изменить refresh токен
    async def get_by_token_hash(self, token_hash: str, *, for_update: bool = False) -> RefreshSession | None:
        statement = select(RefreshSession).where(RefreshSession.refresh_token_hash == token_hash)
        if for_update:
            statement = statement.with_for_update().execution_options(populate_existing=True)
        return await self.session.scalar(statement)

    # Добавляем refresh сессию, отправляем изменения в базу для проверки
    # не фиксируем измнения комитом: требуется commit/rollback после выполнения
    async def add(self, refresh_session: RefreshSession) -> RefreshSession:
        self.session.add(refresh_session)
        await self.session.flush()
        return refresh_session

    # Отзываем все сессии пользователя
    async def revoke_all_for_user(self, user_id: UUID, revoked_at: datetime) -> None:
        statement = update(RefreshSession).where(
            RefreshSession.user_id == user_id, RefreshSession.revoked_at.is_(None),
        ).values(revoked_at=revoked_at)
        await self.session.execute(statement.execution_options(synchronize_session="fetch"))
