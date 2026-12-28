from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr


RefreshToken = Annotated[SecretStr, Field(min_length=1, max_length=256)]


class UserLoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    email: EmailStr
    password: SecretStr = Field(min_length=8, max_length=128)


class RefreshTokensRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    refresh_token: RefreshToken


class LogoutRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    refresh_token: RefreshToken


class TokenPair(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)

    access_token: str = Field(min_length=1, repr=False)
    refresh_token: str = Field(min_length=1, repr=False)
    token_type: Literal["Bearer"]
    access_token_expires_at: datetime
    refresh_token_expires_at: datetime
    session_expires_at: datetime
    session_id: UUID


class TotpLoginChallenge(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)

    challenge_token: str = Field(min_length=1, repr=False)
    expires_at: datetime


class ActiveSessionResponse(BaseModel):
    subject_id: UUID
    subject_type: Literal["user", "guest"]
    session_id: UUID
    role: str = Field(min_length=1)
    expires_at: datetime
    room_name: str
    display_name: str
