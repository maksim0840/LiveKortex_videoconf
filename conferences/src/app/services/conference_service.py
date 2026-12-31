import secrets
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.conference_config import ConferenceSettings
from app.exceptions.livekit_exceptions import LiveKitRoomAlreadyExistsError
from app.exceptions.service_exceptions import (
    ConferenceNotFoundError, ConferencePermissionDeniedError, ConferenceServiceOverloadedError,
)
from app.models import Conference
from app.repositories import ConferenceRepository
from app.schemas.conference_schemas import (
    ConferenceCreateAutomaticallyRequest,
    ConferenceCreateByUserRequest,
    ConferenceDeactivateAutomaticallyRequest,
    ConferenceDeactivateByUserRequest,
    ConferenceDescriptionUpdateRequest,
    ConferenceGetActiveIdsRequest,
    ConferenceGetByIdRequest,
    ConferenceGetByShortIdRequest,
    ConferenceJoinTokenRequest,
    ConferenceNameUpdateRequest,
)
from app.services.livekit_service import ConferenceConnectionDetails, LiveKitService


class ConferenceService:
    def __init__(self, session: AsyncSession, *, livekit_service: LiveKitService | None = None) -> None:
        self.session = session
        self.repository = ConferenceRepository(session)
        self.livekit_service = livekit_service if livekit_service is not None else LiveKitService()
        self.create_max_attempts = ConferenceSettings().conference_create_max_attempts

    # Создаём конференцию по команде пользователя
    async def create_conference_by_user(self, *, owner_id: UUID, started_by_id: UUID, name: str, description: str = "") -> Conference:
        # Валидация параметров через pydantic
        data = ConferenceCreateByUserRequest(owner_id=owner_id, started_by_id=started_by_id, name=name, description=description)
        owner_id = data.owner_id
        started_by_id = data.started_by_id
        name = data.name
        description = data.description

        return await self._create_conference(
            owner_id=owner_id, name=name, description=description,
            manual_start=True, started_by_id=started_by_id,
        )

    # Создаём конференцию автоматически с сохранением указанного владельца
    async def create_conference_automatically(self, *, owner_id: UUID, name: str, description: str = "") -> Conference:
        # Валидация параметров через pydantic
        data = ConferenceCreateAutomaticallyRequest(owner_id=owner_id, name=name, description=description)
        owner_id = data.owner_id
        name = data.name
        description = data.description

        return await self._create_conference(
            owner_id=owner_id, name=name, description=description,
            manual_start=False, started_by_id=None,
        )

    # Общая реализация ручного и автоматического создания конференции в БД и LiveKit
    async def _create_conference(
        self, *, owner_id: UUID, name: str, description: str = "",
        manual_start: bool = False, started_by_id: UUID | None = None,
    ) -> Conference:

        # Пробуем создать сессию несколько попыток
        for _ in range(self.create_max_attempts):
            created_room_name = None
            try:
                short_id = f"{secrets.randbelow(10**10):010d}"
                if await self.repository.get_active_by_short_id(short_id) is not None:
                    continue # пробуем ещё раз если уже есть активная сессия с текущим short_id
                # Создаём конференцию в базе
                conference = await self.repository.add(Conference(
                    owner_id=owner_id,
                    short_id=short_id,
                    name=name,
                    description=description,
                    manual_start=manual_start,
                    started_by_id=started_by_id,
                ))
                # Создаём конференцию на сервере livekit
                await self.livekit_service.create_conference(room_name=short_id, conference_id=conference.id)
                created_room_name = short_id
                await self.session.commit()
                return conference
            # Конференция не создалась в базе из-за нарушения ограничений
            except IntegrityError as error:
                await self.session.rollback() # откатываем запросы к базе
                # Если ошибка связана с существующей конференцией с таким же short_id как в базе - пробуем создать ещё раз; иначе - выходим с ошибкой
                constraint = getattr(getattr(error.orig, "diag", None), "constraint_name", None)
                if constraint != "uq_conferences_active_short_id":
                    raise error
            # Конференция создана в базе но не смогла создаться на livekit сервере т.к. уже существует (защита от рассогласования БД и LiveKit)
            except LiveKitRoomAlreadyExistsError:
                await self.session.rollback() # откатываем запросы к базе
            # Иные ошибки
            except Exception:
                await self.session.rollback() # откатываем запросы к базе
                if created_room_name is not None:
                    await self.livekit_service.delete_room_if_exists(room_name=created_room_name) # удаляем livekit конференцию, если она была создана
                raise

        # Все попытки подключиться создать конференцию - неуспешны
        await self.session.rollback() # откатываем запросы к базе
        raise ConferenceServiceOverloadedError("Conference service is overloaded. Please try again later")

    # Получаем конференцию по UUID, включая отключённые конференции
    async def get_by_id(self, *, conference_id: UUID) -> Conference:
        # Валидация параметров через pydantic
        data = ConferenceGetByIdRequest(conference_id=conference_id)
        conference_id = data.conference_id

        conference = await self.repository.get_by_id(conference_id)
        if conference is None:
            raise ConferenceNotFoundError("Conference not found")
        return conference

    # Получаем только активную конференцию по short_id
    async def get_active_by_short_id(self, *, short_id: str) -> Conference:
        # Валидация параметров через pydantic
        data = ConferenceGetByShortIdRequest(short_id=short_id)
        short_id = data.short_id

        conference = await self.repository.get_active_by_short_id(short_id)
        if conference is None:
            raise ConferenceNotFoundError("Conference not found")
        return conference

    # Получаем id всех активных конференций
    async def get_active_ids(self) -> list[UUID]:
        data = ConferenceGetActiveIdsRequest()
        return await self.repository.get_active_ids()

    # Изменяем имя конференции с блокировкой записи на время транзакции
    async def update_name(self, *, user_id: UUID, conference_id: UUID, name: str) -> Conference:
        # Валидация параметров через pydantic
        data = ConferenceNameUpdateRequest(user_id=user_id, conference_id=conference_id, name=name)
        user_id = data.user_id
        conference_id = data.conference_id
        name = data.name

        try:
            conference = await self.repository.get_by_id(conference_id, for_update=True)
            if conference is None:
                raise ConferenceNotFoundError("Conference not found")

            await self.repository.update_name(conference, name)
            await self.session.commit()
            return conference

        except Exception:
            await self.session.rollback()
            raise

    # Изменяем описание конференции
    async def update_description(self, *, user_id: UUID, conference_id: UUID, description: str) -> Conference:
        # Валидация параметров через pydantic
        data = ConferenceDescriptionUpdateRequest(user_id=user_id, conference_id=conference_id, description=description)
        user_id = data.user_id
        conference_id = data.conference_id
        description = data.description

        try:
            conference = await self.repository.get_by_id(conference_id, for_update=True)
            if conference is None:
                raise ConferenceNotFoundError("Conference not found")

            await self.repository.update_description(conference, description)
            await self.session.commit()
            return conference

        except Exception:
            await self.session.rollback()
            raise

    # Отключаем конференцию по команде пользователя
    async def deactivate_conference_by_user(self, *, user_id: UUID, conference_id: UUID) -> Conference:
        # Валидация параметров через pydantic
        data = ConferenceDeactivateByUserRequest(user_id=user_id, conference_id=conference_id)
        user_id = data.user_id
        conference_id = data.conference_id

        return await self._deactivate_conference(
            conference_id=conference_id, manual_end=True,
            ended_by_id=user_id, skip_livekit_delete=False
        )

    # Отключаем конференцию автоматически без пользователя
    async def deactivate_conference_automatically(
            self, *, conference_id: UUID,
            skip_livekit_delete: bool = True    # пропустить удаление конференции в livekit (если уже известно об её отсутствии)
    ) -> Conference:
        # Валидация параметров через pydantic
        data = ConferenceDeactivateAutomaticallyRequest(
            conference_id=conference_id, skip_livekit_delete=skip_livekit_delete,
        )
        conference_id = data.conference_id
        skip_livekit_delete = data.skip_livekit_delete

        return await self._deactivate_conference(
            conference_id=conference_id, manual_end=False,
            ended_by_id=None, skip_livekit_delete=skip_livekit_delete
        )

    # Общая реализация ручного и автоматического завершения конференции в БД и LiveKit
    async def _deactivate_conference(
            self, *, conference_id: UUID, manual_end: bool = False, ended_by_id: UUID | None = None,
            skip_livekit_delete: bool = False # пропустить удаление конференции в livekit (если уже известно об её отсутствии)
    ) -> Conference:
        try:
            conference = await self.repository.get_by_id(conference_id, for_update=True)
            if conference is None:
                raise ConferenceNotFoundError("Conference not found")

            if conference.is_active:
                # Удаляем конференцию из LiveKit
                if not skip_livekit_delete:
                    await self.livekit_service.delete_room_if_exists(room_name=conference.short_id) # удаляем с сервера LiveKit
                # Удаляем деактивируем конференцию из базы данных
                ended_at = datetime.now(timezone.utc)
                await self.repository.deactivate(conference, ended_at=ended_at, manual_end=manual_end, ended_by_id=ended_by_id) # помечаем как неактивную в базе данных

            await self.session.commit()
            return conference

        except Exception:
            await self.session.rollback()
            raise

    # Выдаём токен подключения только для активной конференции из базы данных
    async def get_join_token_to_active_conference(self, *, user_id: UUID, user_name: str, short_id: str) -> ConferenceConnectionDetails:
        # Валидация параметров через pydantic
        data = ConferenceJoinTokenRequest(user_id=user_id, user_name=user_name, short_id=short_id)
        user_id = str(data.user_id)
        user_name = data.user_name
        short_id = data.short_id

        try:
            # Проверяем, что конференция помечена активной в базе данных
            conference = await self.repository.get_active_by_short_id(short_id, for_update=True)
            if conference is None:
                raise ConferenceNotFoundError("Active conference not found")
            #  Создаём токен подключения к конференции через LiveKit
            connection = await self.livekit_service.get_join_token(
                user_id=user_id, user_name=user_name, room_name=conference.short_id,
            )
            await self.session.commit()
            return connection
        except Exception:
            await self.session.rollback()
            raise
