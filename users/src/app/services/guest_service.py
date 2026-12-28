from uuid import UUID

from datetime import datetime, timedelta, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.config.token_config import TokenSettings
from app.models import Guest
from app.repositories import GuestRepository
from app.schemas.guest_schemas import GuestCreateRequest, GuestGetByIdRequest
from app.exceptions.service_exceptions import GuestNotFoundError


class GuestService:
    def __init__(self, session: AsyncSession) -> None:
        # Продолжительность доступа гостя
        lifetime = timedelta(seconds=TokenSettings().guest_session_max_lifetime_seconds)
        if lifetime <= timedelta(0):
            raise ValueError("Guest lifetime must be positive")

        self.session = session
        self.repository = GuestRepository(session)
        self.lifetime = lifetime

    # Создаём гостевую сессию пользователя
    async def create_guest(self, *, display_name: str, room_name: str) -> Guest:
        # Валидация параметров через pydantic
        data = GuestCreateRequest(display_name=display_name, room_name=room_name)
        display_name = data.display_name
        room_name = data.room_name

        now = datetime.now(timezone.utc)
        guest = Guest(
            display_name=display_name,
            room_name=room_name,
            created_at=now,
            expires_at=now + self.lifetime,
        )
        try:
            await self.repository.add(guest)
            await self.session.commit()
        except Exception:
            await self.session.rollback()
            raise
        return guest

    async def get_guest_by_id(self, *, guest_id: UUID) -> Guest:
        # Валидация параметров через pydantic
        data = GuestGetByIdRequest(guest_id=guest_id)
        guest_id = data.guest_id

        guest = await self.repository.get_by_id(guest_id)
        if guest is None:
            raise GuestNotFoundError("Guest not found")
        return guest
