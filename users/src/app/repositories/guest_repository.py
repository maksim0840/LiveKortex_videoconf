from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Guest


class GuestRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, guest_id: UUID) -> Guest | None:
        return await self.session.get(Guest, guest_id)

    # Добавляем пользователя, отправляем изменения в базу для проверки
    # не фиксируем измнения комитом: требуется commit/rollback после выполнения
    async def add(self, guest: Guest) -> Guest:
        self.session.add(guest)
        await self.session.flush()
        return guest
