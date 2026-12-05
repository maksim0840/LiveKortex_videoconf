from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, SecretStr, StringConstraints


TotpCode = Annotated[
    str,
    StringConstraints(strict=True, min_length=6, max_length=6, pattern=r"^[0-9]{6}$"),
    Field(repr=False),
]
Password = Annotated[SecretStr, Field(min_length=8, max_length=128)]


class BeginTotpSetupRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    user_id: UUID
    password: Password


class ConfirmTotpSetupRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    user_id: UUID
    code: TotpCode


class VerifyTotpLoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    challenge_token: SecretStr = Field(min_length=1, max_length=4096)
    code: TotpCode


class DisableTotpRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    user_id: UUID
    password: Password
    code: TotpCode
