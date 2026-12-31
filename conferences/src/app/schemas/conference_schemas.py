from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, StringConstraints


ConferenceName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255),
]

ConferenceShortId = Annotated[
    str, StringConstraints(min_length=10, max_length=10, pattern=r"^[0-9]{10}$"),
]


# Создание конференции по команде пользователя
class ConferenceCreateByUserRequest(BaseModel):
    model_config = ConfigDict(extra="forbid") # запрещаем ввод лишних полей

    owner_id: UUID
    started_by_id: UUID
    name: ConferenceName
    description: str = ""


# Автоматическое создание конференции с указанным владельцем
class ConferenceCreateAutomaticallyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    owner_id: UUID
    name: ConferenceName
    description: str = ""


# Получение конференции по UUID
class ConferenceGetByIdRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    conference_id: UUID


# Получение активной конференции по короткому идентификатору
class ConferenceGetByShortIdRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    short_id: ConferenceShortId


class ConferenceGetActiveIdsRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")


# Изменение имени конференции
class ConferenceNameUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: UUID
    conference_id: UUID
    name: ConferenceName


# Изменение описания конференции
class ConferenceDescriptionUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: UUID
    conference_id: UUID
    description: str


# Отключение конференции по команде пользователя
class ConferenceDeactivateByUserRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: UUID
    conference_id: UUID


# Автоматическое отключение конференции
class ConferenceDeactivateAutomaticallyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    conference_id: UUID
    skip_livekit_delete: bool = True


# Получение токена подключения к активной конференции
class ConferenceJoinTokenRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: UUID
    user_name: str # ограничение типа - ответственность сервиса users
    short_id: ConferenceShortId
