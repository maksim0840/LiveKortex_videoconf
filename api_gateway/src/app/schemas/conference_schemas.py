from datetime import datetime
from uuid import UUID

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints


class ConferenceDetails(BaseModel):
    id: UUID
    owner_id: UUID
    short_id: str
    name: str
    description: str | None = None
    is_active: bool
    created_at: datetime
    updated_at: datetime
    started_at: datetime
    manual_start: bool
    started_by_id: UUID | None = None
    ended_at: datetime | None = None
    manual_end: bool
    ended_by_id: UUID | None = None


class ConferenceJoinDetails(BaseModel):
    server_url: str = Field(min_length=1)
    user_token: str = Field(min_length=1, repr=False)
    user_name: str


ConferenceName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]
ConferenceShortId = Annotated[str, StringConstraints(min_length=10, max_length=10, pattern=r"^[0-9]{10}$")]


class ConferenceCreateByUserRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: ConferenceName
    description: str | None = None


class ConferenceNameUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: ConferenceName


class ConferenceDescriptionUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    description: str


class ConferenceJoinTokenRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    short_id: ConferenceShortId


class ConferenceGuestCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    short_id: ConferenceShortId
    display_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
