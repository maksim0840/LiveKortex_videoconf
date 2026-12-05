from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, SecretStr, StringConstraints

from app.schemas.auth_schemas import TokenPair
from app.schemas.guest_schemas import GuestResponse


class ConferenceJoinTokenRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    access_token: SecretStr = Field(min_length=1, max_length=4096)
    room_name: str = Field(min_length=1, max_length=255, pattern=r"\S")


class ConferenceCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    access_token: SecretStr = Field(min_length=1, max_length=4096)


class ConferenceResponse(BaseModel):
    room_name: str
    room_sid: str


class ConferenceAndGuestCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    display_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class ConferenceGuestJoinTokenRequest(ConferenceAndGuestCreateRequest):
    room_name: str = Field(min_length=1, max_length=255, pattern=r"\S")


class GuestConferenceResponse(BaseModel):
    conference: ConferenceResponse
    guest: GuestResponse
    tokens: TokenPair


class ConferenceConnectionDetails(BaseModel):
    server_url: str
    participant_name: str = ""
    participant_token: str = Field(repr=False)


class GuestConferenceJoinResponse(GuestConferenceResponse):
    connection: ConferenceConnectionDetails
