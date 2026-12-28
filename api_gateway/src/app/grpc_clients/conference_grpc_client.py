import grpc
from lk.conferences.v1.conferences_pb2 import (
    CreateConferenceRequest, CreateConferenceResponse,
    DeactivateConferenceRequest, DeactivateConferenceResponse,
    GetActiveConferenceByShortIdRequest, GetActiveConferenceByShortIdResponse,
    GetConferenceByIdRequest, GetConferenceByIdResponse,
    GetJoinTokenToActiveConferenceRequest, GetJoinTokenToActiveConferenceResponse,
    UpdateConferenceDescriptionRequest, UpdateConferenceDescriptionResponse,
    UpdateConferenceNameRequest, UpdateConferenceNameResponse,
)
from lk.conferences.v1.conferences_pb2_grpc import ConferencesServiceStub

from app.grpc_clients.error_handling import conference_errors


# gRPC-клиент управления конференциями и получения токенов входа в микросервисе conference
class ConferenceGrpcClient:
    def __init__(self, channel: grpc.aio.Channel, *, timeout: float = 5.0) -> None:
        self.stub = ConferencesServiceStub(channel)
        self.timeout = timeout

    async def create_conference(self, *, owner_id: str, name: str, description: str | None = None) -> CreateConferenceResponse:
        async with conference_errors():
            request = CreateConferenceRequest(owner_id=owner_id, name=name)
            if description is not None:
                request.description = description
            return await self.stub.CreateConference(request, timeout=self.timeout)

    async def get_conference_by_id(self, *, conference_id: str) -> GetConferenceByIdResponse:
        async with conference_errors():
            request = GetConferenceByIdRequest(conference_id=conference_id)
            return await self.stub.GetConferenceById(request, timeout=self.timeout)

    async def get_active_conference_by_short_id(self, *, short_id: str) -> GetActiveConferenceByShortIdResponse:
        async with conference_errors():
            request = GetActiveConferenceByShortIdRequest(short_id=short_id)
            return await self.stub.GetActiveConferenceByShortId(request, timeout=self.timeout)

    async def update_conference_name(self, *, user_id: str, conference_id: str, name: str) -> UpdateConferenceNameResponse:
        async with conference_errors():
            request = UpdateConferenceNameRequest(user_id=user_id, conference_id=conference_id, name=name)
            return await self.stub.UpdateConferenceName(request, timeout=self.timeout)

    async def update_conference_description(self, *, user_id: str, conference_id: str, description: str) -> UpdateConferenceDescriptionResponse:
        async with conference_errors():
            request = UpdateConferenceDescriptionRequest(user_id=user_id, conference_id=conference_id, description=description)
            return await self.stub.UpdateConferenceDescription(request, timeout=self.timeout)

    async def deactivate_conference(self, *, user_id: str, conference_id: str) -> DeactivateConferenceResponse:
        async with conference_errors():
            request = DeactivateConferenceRequest(user_id=user_id, conference_id=conference_id)
            return await self.stub.DeactivateConference(request, timeout=self.timeout)

    async def get_join_token_to_active_conference(self, *, user_id: str, user_name: str, short_id: str) -> GetJoinTokenToActiveConferenceResponse:
        async with conference_errors():
            request = GetJoinTokenToActiveConferenceRequest(user_id=user_id, user_name=user_name, short_id=short_id)
            return await self.stub.GetJoinTokenToActiveConference(request, timeout=self.timeout)
