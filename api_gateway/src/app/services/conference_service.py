from uuid import UUID

from app.exceptions.service_exceptions import (
    PermissionDeniedError,
)
from app.grpc_clients.conference_grpc_client import ConferenceGrpcClient
from app.schemas.conference_schemas import ConferenceDetails, ConferenceJoinDetails
from app.schemas.guest_schemas import GuestAccess
from livekortex_common.security.jwt_token_decoder import AccessTokenClaims
from app.services.guest_service import GuestService
from app.services.serialization import parse_conference_response
from app.services.user_service import UserService


class ConferenceService:
    def __init__(self, client: ConferenceGrpcClient, *, user_service: UserService, guest_service: GuestService) -> None:
        self.client = client
        self.user_service = user_service
        self.guest_service = guest_service

    async def create_guest_for_active_conference(self, *, short_id: str, display_name: str) -> GuestAccess:
        response = await self.client.get_active_conference_by_short_id(short_id=short_id)
        conference = parse_conference_response(response.conference, ConferenceDetails)
        return await self.guest_service.create_guest(display_name=display_name, room_name=conference.short_id)

    async def create_conference_by_user(self, *, principal: AccessTokenClaims, name: str, description: str | None = None) -> ConferenceDetails:
        if principal.subject_type != "user":
            raise PermissionDeniedError("Guests cannot create conference")
        response = await self.client.create_conference_by_user(
            owner_id=str(principal.subject_id), started_by_id=str(principal.subject_id),
            name=name, description=description,
        )
        return parse_conference_response(response.conference, ConferenceDetails)

    async def get_conference_by_id(self, *, principal: AccessTokenClaims, conference_id: UUID) -> ConferenceDetails:
        response = await self.client.get_conference_by_id(conference_id=str(conference_id))
        conference = parse_conference_response(response.conference, ConferenceDetails)
        if principal.subject_type == "guest" and principal.room_name != conference.short_id:
            raise PermissionDeniedError("Guest cannot access this conference")
        return conference

    async def get_active_conference_by_short_id(self, *, principal: AccessTokenClaims, short_id: str) -> ConferenceDetails:
        if principal.subject_type == "guest" and principal.room_name != short_id:
            raise PermissionDeniedError("Guest cannot access this conference")
        response = await self.client.get_active_conference_by_short_id(short_id=short_id)
        return parse_conference_response(response.conference, ConferenceDetails)

    async def update_conference_name(self, *, principal: AccessTokenClaims, conference_id: UUID, name: str) -> ConferenceDetails:
        if principal.subject_type != "user":
            raise PermissionDeniedError("User access required")
        response = await self.client.update_conference_name(
            user_id=str(principal.subject_id), conference_id=str(conference_id), name=name,
        )
        return parse_conference_response(response.conference, ConferenceDetails)

    async def update_conference_description(self, *, principal: AccessTokenClaims, conference_id: UUID, description: str) -> ConferenceDetails:
        if principal.subject_type != "user":
            raise PermissionDeniedError("User access required")
        response = await self.client.update_conference_description(
            user_id=str(principal.subject_id), conference_id=str(conference_id), description=description,
        )
        return parse_conference_response(response.conference, ConferenceDetails)

    async def deactivate_conference_by_user(self, *, principal: AccessTokenClaims, conference_id: UUID) -> ConferenceDetails:
        if principal.subject_type != "user":
            raise PermissionDeniedError("User access required")
        response = await self.client.deactivate_conference_by_user(
            user_id=str(principal.subject_id), conference_id=str(conference_id)
        )
        return parse_conference_response(response.conference, ConferenceDetails)

    async def get_join_token_to_active_conference(self, *, principal: AccessTokenClaims, short_id: str) -> ConferenceJoinDetails:
        # Проверяем возможность доступа к конференции
        if principal.subject_type == "guest" and principal.room_name != short_id:
            raise PermissionDeniedError("Guest cannot join this conference")

        # Получаем имя, подключающегося человека
        if principal.subject_type == "guest":
            guest = await self.guest_service.get_guest_by_id(guest_id=principal.subject_id)
            display_name = guest.display_name
        elif principal.subject_type == "user":
            user = await self.user_service.get_user_by_id(user_id=principal.subject_id)
            display_name = user.display_name
        else:
            raise PermissionDeniedError("Unsupported subject type")

        # Отправляем запрос на получения токена подключения к конференции
        response = await self.client.get_join_token_to_active_conference(
            user_id=str(principal.subject_id), user_name=display_name, short_id=short_id,
        )
        return parse_conference_response(response.connection, ConferenceJoinDetails)
