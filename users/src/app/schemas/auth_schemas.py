"""Входные данные будущих операций аутентификации, не прямые запросы к таблице."""

from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr


class UserLoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid") # запрещаем ввод лишних полей

    email: EmailStr
    password: SecretStr = Field(min_length=8, max_length=128)


class RefreshTokensRequest(BaseModel):
    model_config = ConfigDict(extra="forbid") # запрещаем ввод лишних полей

    refresh_token: SecretStr = Field(min_length=1, max_length=256)


class LogoutRequest(BaseModel):
    model_config = ConfigDict(extra="forbid") # запрещаем ввод лишних полей

    refresh_token: SecretStr = Field(min_length=1, max_length=256)


class GuestSessionCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    guest_id: UUID
