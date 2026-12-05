from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, SecretStr, StringConstraints


TotpCode = Annotated[
    str,
    StringConstraints(strict=True, min_length=6, max_length=6, pattern=r"^[0-9]{6}$"),
    Field(repr=False),
]
Password = Annotated[SecretStr, Field(min_length=8, max_length=128)]


class BeginTotpSetupRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    password: Password


class ConfirmTotpSetupRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    code: TotpCode


class VerifyTotpLoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    challenge_token: SecretStr = Field(min_length=1, max_length=4096)
    code: TotpCode


class DisableTotpRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    password: Password
    code: TotpCode


class TotpSetup(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)

    provisioning_uri: str = Field(min_length=1, repr=False)
    secret: str = Field(min_length=1, repr=False)


class TotpConfirmation(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)

    two_factor_enabled: bool
    confirmed_at: datetime
