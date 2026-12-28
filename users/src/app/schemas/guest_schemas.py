from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, StringConstraints, Field


class GuestCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid") # запрещаем ввод лишних полей

    display_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    room_name: str # ограничение типа - ответственность сервиса conferences


class GuestGetByIdRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    guest_id: UUID
