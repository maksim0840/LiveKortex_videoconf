import asyncio
import json
import secrets
from datetime import datetime, timedelta, timezone
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import aiohttp
from livekit import api

from app.config.livekit_config import LiveKitSettings
from app.exceptions.service_exceptions import (
    AlreadyExistsError, LiveKitServiceError, LiveKitTimeoutError, LiveKitUnavailableError, NotFoundError,
    AuthenticationError, PermissionDeniedError,
)
from app.schemas.conference_schemas import (
    ConferenceConnectionDetails, ConferenceResponse, GuestConferenceResponse, GuestConferenceJoinResponse,
)
from app.security.jwt_tokens import AuthenticatedPrincipal
from app.services.auth_service import AuthService
from app.services.guest_service import GuestService


@asynccontextmanager
async def livekit_errors() -> AsyncIterator[None]:
    try:
        yield
    except api.ServerError as error:
        exceptions = {
            "already_exists": AlreadyExistsError,
            "not_found": NotFoundError,
            "unavailable": LiveKitUnavailableError,
            "deadline_exceeded": LiveKitTimeoutError,
        }
        exception = exceptions.get(error.code, LiveKitServiceError)
        raise exception("LiveKit request failed") from None
    except asyncio.TimeoutError:
        raise LiveKitTimeoutError("LiveKit request timed out") from None
    except aiohttp.ClientError:
        raise LiveKitUnavailableError("LiveKit service unavailable") from None


class ConferenceService:
    def __init__(self, settings: LiveKitSettings, *, guest_service: GuestService, auth_service: AuthService) -> None:
        if not settings.livekit_api_key or not settings.livekit_api_secret or not settings.livekit_url:
            raise LiveKitUnavailableError("LiveKit is not configured")
        self.settings = settings
        self._api_url = settings.livekit_api_url or settings.livekit_url
        self.guest_service = guest_service
        self.auth_service = auth_service
        self._create_lock = asyncio.Lock()

    def _client(self) -> api.LiveKitAPI:
        return api.LiveKitAPI(
            url=self._api_url,
            api_key=self.settings.livekit_api_key,
            api_secret=self.settings.livekit_api_secret.get_secret_value(),
            timeout=aiohttp.ClientTimeout(total=10), failover=False,
        )

    async def _available_room_name(self, client: api.LiveKitAPI) -> str:
        for _ in range(10):
            room_name = f"{secrets.randbelow(10**10):010d}"
            existing = await client.room.list_rooms(api.ListRoomsRequest(names=[room_name]))
            if not existing.rooms:
                return room_name
        raise AlreadyExistsError("Could not generate an available conference name")

    async def create_conference(self, *, principal: AuthenticatedPrincipal) -> ConferenceResponse:
        if principal.subject_type != "user":
            raise PermissionDeniedError("Guests cannot create conferences")
        async with self._create_lock, livekit_errors(), self._client() as client:
            room_name = await self._available_room_name(client)
            room = await client.room.create_room(api.CreateRoomRequest(
                name=room_name, metadata=json.dumps({"created_by": str(principal.subject_id)}),
            ))
            return ConferenceResponse(room_name=room.name, room_sid=room.sid)

    async def create_conference_and_guest(self, *, display_name: str) -> GuestConferenceResponse:
        async with self._create_lock, livekit_errors(), self._client() as client:
            room_name = await self._available_room_name(client)
            access = await self.guest_service.create_guest(display_name=display_name, room_name=room_name)
            try:
                room = await client.room.create_room(api.CreateRoomRequest(
                    name=room_name, metadata=json.dumps({"created_by": str(access.guest.id)}),
                ))
                return GuestConferenceResponse(
                    conference=ConferenceResponse(room_name=room.name, room_sid=room.sid),
                    guest=access.guest, tokens=access.tokens,
                )
            except (Exception, asyncio.CancelledError):
                await self._revoke_guest_session(access.tokens.refresh_token)
                raise

    async def _revoke_guest_session(self, refresh_token: str) -> None:
        try:
            await asyncio.shield(self.auth_service.logout(refresh_token=refresh_token))
        except Exception:
            pass

    async def create_guest_and_get_join_token(self, *, room_name: str, display_name: str) -> GuestConferenceJoinResponse:
        async with livekit_errors(), self._client() as client:
            existing = await client.room.list_rooms(api.ListRoomsRequest(names=[room_name]))
            if not existing.rooms:
                raise NotFoundError("Conference not found")
            room = existing.rooms[0]
            access = await self.guest_service.create_guest(display_name=display_name, room_name=room_name)
            try:
                principal = AuthenticatedPrincipal(
                    subject_id=access.guest.id, subject_type="guest", session_id=access.tokens.session_id,
                    role="guest", room_name=room_name, display_name=access.guest.display_name,
                    expires_at=min(access.tokens.access_token_expires_at, access.tokens.session_expires_at,
                                   access.guest.expires_at),
                )
                return GuestConferenceJoinResponse(
                    conference=ConferenceResponse(room_name=room.name, room_sid=room.sid),
                    guest=access.guest, tokens=access.tokens,
                    connection=self._connection_details(room_name=room_name, principal=principal),
                )
            except (Exception, asyncio.CancelledError):
                await self._revoke_guest_session(access.tokens.refresh_token)
                raise

    async def get_join_token(self, *, room_name: str, principal: AuthenticatedPrincipal) -> ConferenceConnectionDetails:
        if principal.subject_type == "guest" and principal.room_name != room_name:
            raise PermissionDeniedError("Guest cannot join this conference")
        async with livekit_errors(), self._client() as client:
            existing = await client.room.list_rooms(api.ListRoomsRequest(names=[room_name]))
            if not existing.rooms:
                raise NotFoundError("Conference not found")
            return self._connection_details(room_name=room_name, principal=principal)

    def _connection_details(self, *, room_name: str, principal: AuthenticatedPrincipal) -> ConferenceConnectionDetails:
        token = api.AccessToken(
            self.settings.livekit_api_key, self.settings.livekit_api_secret.get_secret_value(),
        )
        token = token.with_grants(api.VideoGrants(room_join=True, room=room_name, room_create=False))
        remaining = int((principal.expires_at - datetime.now(timezone.utc)).total_seconds())
        if remaining <= 0:
            raise AuthenticationError("Access token has expired")
        token = token.with_ttl(timedelta(seconds=min(300, remaining)))
        token = token.with_identity(f"{principal.subject_type}:{principal.subject_id}:{principal.session_id}")
        name = principal.display_name or ("Участник" if principal.subject_type == "user" else "Гость")
        token = token.with_name(name)
        return ConferenceConnectionDetails(server_url=self.settings.livekit_url, participant_token=token.to_jwt(), participant_name=name)
