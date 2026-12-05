from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.schemas.auth_schemas import TokenPair


class GuestCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    display_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    room_name: str = Field(min_length=1, max_length=255, pattern=r"\S")


class GuestResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)

    id: UUID
    display_name: str
    room_name: str
    created_at: datetime
    expires_at: datetime
    revoked_at: datetime | None = None


class GuestAccess(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)

    guest: GuestResponse
    tokens: TokenPair
