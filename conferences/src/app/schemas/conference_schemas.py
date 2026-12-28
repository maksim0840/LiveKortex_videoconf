from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, StringConstraints


ConferenceName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255),
]

ConferenceShortId = Annotated[
    str, StringConstraints(min_length=10, max_length=10, pattern=r"^[0-9]{10}$"),
]


# Создание конференции
class ConferenceCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid") # запрещаем ввод лишних полей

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


# Отключение конференции
class ConferenceDeactivateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: UUID
    conference_id: UUID


# Получение токена подключения к активной конференции
class ConferenceJoinTokenRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: UUID
    user_name: str # ограничение типа - ответственность сервиса users
    short_id: ConferenceShortId
