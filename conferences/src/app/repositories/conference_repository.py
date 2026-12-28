from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Conference


class ConferenceRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    # Получаем конференцию по id
    # с возможностью блокировки записи на обновление
    async def get_by_id(self, conference_id: UUID, *, for_update: bool = False) -> Conference | None:
        return await self.session.get(
            Conference, conference_id, populate_existing=for_update,
            with_for_update=True if for_update else None,
        )

    # Получаем активную конференцию по short_id
    # с возможностью блокировки записи на обновление
    async def get_active_by_short_id(self, short_id: str, *, for_update: bool = False) -> Conference | None:
        statement = select(Conference).where(
            Conference.short_id == short_id, Conference.is_active.is_(True),
        )
        if for_update:
            statement = statement.with_for_update()
        return await self.session.scalar(statement.execution_options(populate_existing=for_update))

    # Добавляем конференцию
    # не фиксируем измнения комитом: требуется commit/rollback после выполнения
    async def add(self, conference: Conference) -> Conference:
        self.session.add(conference)
        await self.session.flush()
        return conference

    # Изменяем имя конференции
    # не фиксируем измнения комитом: требуется commit/rollback после выполнения
    async def update_name(self, conference: Conference, name: str) -> None:
        conference.name = name
        await self.session.flush()

    # Изменяем описание конференции
    # не фиксируем измнения комитом: требуется commit/rollback после выполнения
    async def update_description(self, conference: Conference, description: str) -> None:
        conference.description = description
        await self.session.flush()

    # Отключаем конференцию (помечаем как неактивную)
    # не фиксируем измнения комитом: требуется commit/rollback после выполнения
    async def deactivate(self, conference: Conference) -> None:
        conference.is_active = False
        await self.session.flush()
