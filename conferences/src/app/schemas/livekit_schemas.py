from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, StringConstraints


LiveKitIdentity = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255),
]

LiveKitRoomName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255),
]


class LiveKitGetConferenceIdsRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")


# Обращение к комнате LiveKit
class LiveKitRoomRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    room_name: LiveKitRoomName


# Создание комнаты LiveKit
class LiveKitRoomCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    room_name: LiveKitRoomName
    conference_id: UUID


# Получение токена подключения участника
class LiveKitJoinTokenRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: LiveKitIdentity
    user_name: str
    room_name: LiveKitRoomName
