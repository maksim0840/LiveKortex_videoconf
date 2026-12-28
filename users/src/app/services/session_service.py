from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, SecretStr
from sqlalchemy.ext.asyncio import AsyncSession

from livekortex_common.exceptions.security_exceptions import InvalidAccessTokenError
from app.repositories import GuestRepository, RefreshSessionRepository, UserRepository
from livekortex_common.security.jwt_token_decoder import JwtTokenDecoder


class AuthenticateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    access_token: SecretStr = Field(min_length=1, max_length=4096)


@dataclass(frozen=True)
class ActiveSession:
    subject_id: UUID
    subject_type: str
    session_id: UUID
    role: str
    expires_at: datetime
    room_name: str
    display_name: str


class SessionService:
    def __init__(self, session: AsyncSession) -> None:
        self.token_decoder = JwtTokenDecoder()
        self.sessions = RefreshSessionRepository(session)
        self.users = UserRepository(session)
        self.guests = GuestRepository(session)

    async def authenticate(self, *, access_token: str) -> ActiveSession:
        data = AuthenticateRequest(access_token=access_token)
        claims = self.token_decoder.decode_access_token(data.access_token.get_secret_value())
        current = await self.sessions.get_by_id(claims.session_id)
        now = datetime.now(timezone.utc)
        if current is None or current.revoked_at is not None or current.expires_at <= now:
            raise InvalidAccessTokenError("Session is not active")
        if claims.subject_type == "user":
            if current.user_id != claims.subject_id or current.guest_id is not None:
                raise InvalidAccessTokenError("Invalid session owner")
            owner = await self.users.get_by_id(claims.subject_id)
            if owner is None or not owner.is_active:
                raise InvalidAccessTokenError("User is not active")
            role, room = owner.role.value, ""
        else:
            if current.guest_id != claims.subject_id or current.user_id is not None:
                raise InvalidAccessTokenError("Invalid session owner")
            owner = await self.guests.get_by_id(claims.subject_id)
            if (owner is None or owner.revoked_at is not None or owner.expires_at <= now
                    or owner.room_name != claims.room_name):
                raise InvalidAccessTokenError("Guest is not active")
            role, room = "guest", owner.room_name
        expires = min(claims.expires_at, current.expires_at)
        if claims.subject_type == "guest":
            expires = min(expires, owner.expires_at)
        if expires <= datetime.now(timezone.utc):
            raise InvalidAccessTokenError("Access token has expired")
        return ActiveSession(claims.subject_id, claims.subject_type, current.id, role, expires, room, owner.display_name)
