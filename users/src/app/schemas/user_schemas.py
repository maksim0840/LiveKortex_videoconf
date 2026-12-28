from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr, StringConstraints


class UserRegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid") # запрещаем ввод лишних полей

    email: EmailStr
    password: SecretStr = Field(min_length=8, max_length=128)
    # Строка с правилами валидации с целью автоматического пропуска пробелов по краям
    display_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class UserGetByIdRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: UUID
