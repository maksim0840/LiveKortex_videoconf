import asyncio
import json
from dataclasses import dataclass, field
from datetime import timedelta
from uuid import UUID

import aiohttp
from livekit import api

from app.config.livekit_config import LiveKitSettings
from app.exceptions.livekit_exceptions import LiveKitInvalidRoomMetadataError, LiveKitRoomAlreadyExistsError, LiveKitRoomNotFoundError
from app.schemas.livekit_schemas import LiveKitGetConferenceIdsRequest, LiveKitJoinTokenRequest, LiveKitRoomCreateRequest, LiveKitRoomRequest
from app.services.livekit_error_handling import livekit_errors


# Данные подключения к конференции
@dataclass(frozen=True)
class ConferenceConnectionDetails:
    server_url: str
    user_token: str = field(repr=False)
    user_name: str


class LiveKitService:
    def __init__(self, settings: LiveKitSettings | None = None) -> None:
        self.settings = settings if settings is not None else LiveKitSettings()
        self._create_lock = asyncio.Lock() # лок на создание конференций (одновременно сервис может создавать только по 1 конференции)

    # Создаём клиент управляющего API LiveKit
    def _livekit_api(self) -> api.LiveKitAPI:
        return api.LiveKitAPI(
            url=self.settings.livekit_url,
            api_key=self.settings.livekit_api_key,
            api_secret=self.settings.livekit_api_secret.get_secret_value(),
            timeout=aiohttp.ClientTimeout(total=10), failover=False,
        )

    # Проверяем существование комнаты через уже открытый клиент livekit_api
    async def _room_exists(self, livekit_api: api.LiveKitAPI, room_name: str) -> bool:
        existing = await livekit_api.room.list_rooms(api.ListRoomsRequest(names=[room_name]))
        return bool(existing.rooms)

    # Получаем id конференций из metadata существующих комнат
    async def get_conference_ids(self) -> list[UUID]:
        data = LiveKitGetConferenceIdsRequest()

        async with livekit_errors(), self._livekit_api() as livekit_api:
            response = await livekit_api.room.list_rooms(api.ListRoomsRequest())
            conference_ids = []
            for room in response.rooms:
                try:
                    metadata = json.loads(room.metadata) # выгружаем информацию из json словаря, хранящегося в метаданных команты
                    if not isinstance(metadata, dict) or not isinstance(metadata.get("conference_id"), str):
                        raise ValueError("Room metadata must contain a conference_id string")
                    conference_ids.append(UUID(metadata["conference_id"]))
                except ValueError as error:
                    raise LiveKitInvalidRoomMetadataError("Invalid conference_id in LiveKit room metadata") from error
            return conference_ids

    # Создаём комнату и возвращаем её SID
    async def create_conference(self, *, room_name: str, conference_id: UUID) -> str:
        # Валидация параметров через pydantic
        data = LiveKitRoomCreateRequest(room_name=room_name, conference_id=conference_id)
        room_name = data.room_name
        conference_id = str(data.conference_id)

        async with self._create_lock, livekit_errors(), self._livekit_api() as livekit_api:
            if await self._room_exists(livekit_api, room_name):
                raise LiveKitRoomAlreadyExistsError("LiveKit room already exists")
            metadata = {
                "conference_id": conference_id,
            }
            room = await livekit_api.room.create_room(api.CreateRoomRequest(name=room_name, metadata=json.dumps(metadata)))
            return room.sid

    # Выдаём токен подключения к существующей комнате
    async def get_join_token(self, *, user_id: str, user_name: str, room_name: str) -> ConferenceConnectionDetails:
        # Валидация параметров через pydantic
        data = LiveKitJoinTokenRequest(user_id=user_id, user_name=user_name, room_name=room_name)
        user_id = data.user_id
        user_name = data.user_name
        room_name = data.room_name

        async with livekit_errors(), self._livekit_api() as livekit_api:
            if not await self._room_exists(livekit_api, room_name):
                raise LiveKitRoomNotFoundError("LiveKit room not found")
            return self._connection_details(user_id=user_id, user_name=user_name, room_name=room_name)

    # Формируем данные подключения и токен участника на 5 минут (пользователь должен успеть подключиться за 5 минут)
    def _connection_details(self, *, user_id: str, user_name: str, room_name: str) -> ConferenceConnectionDetails:
        token = api.AccessToken(
            self.settings.livekit_api_key, self.settings.livekit_api_secret.get_secret_value(),
        )
        token = token.with_grants(api.VideoGrants(room_join=True, room=room_name, room_create=False))
        token = token.with_ttl(timedelta(seconds=300))
        token = token.with_identity(user_id)
        token = token.with_name(user_name)
        return ConferenceConnectionDetails(
            server_url=self.settings.livekit_url,
            user_token=token.to_jwt(),
            user_name=user_name,
        )

    # Удаляем комнату и отключаем всех её участников
    async def delete_room(self, *, room_name: str) -> None:
        # Валидация параметров через pydantic
        data = LiveKitRoomRequest(room_name=room_name)
        room_name = data.room_name

        async with self._create_lock, livekit_errors(), self._livekit_api() as livekit_api:
            await livekit_api.room.delete_room(api.DeleteRoomRequest(room=room_name))

    # Удаляем комнату, если она ещё существует в LiveKit
    async def delete_room_if_exists(self, *, room_name: str) -> None:
        try:
            await self.delete_room(room_name=room_name)
        except LiveKitRoomNotFoundError: # игнорим ошибку в том случае, если конференция уже была удалена
            return
