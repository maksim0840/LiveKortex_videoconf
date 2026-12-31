import grpc
from lk.conferences.v1.conferences_pb2 import (
    CreateConferenceByUserRequest, CreateConferenceByUserResponse,
    DeactivateConferenceByUserRequest, DeactivateConferenceByUserResponse,
    GetActiveConferenceByShortIdRequest, GetActiveConferenceByShortIdResponse,
    GetConferenceByIdRequest, GetConferenceByIdResponse,
    GetJoinTokenToActiveConferenceRequest, GetJoinTokenToActiveConferenceResponse,
    UpdateConferenceDescriptionRequest, UpdateConferenceDescriptionResponse,
    UpdateConferenceNameRequest, UpdateConferenceNameResponse,
)
from lk.conferences.v1.conferences_pb2_grpc import ConferencesServiceServicer

from app.database import SessionFactory
from app.grpc_api.error_handling import grpc_errors
from app.grpc_api.serialization import conference_response, connection_details_response
from app.services.conference_service import ConferenceService


# Обработчики gRPC-запросов сервиса конференций
class ConferencesGrpcApi(ConferencesServiceServicer):

    async def CreateConferenceByUser(self, request: CreateConferenceByUserRequest, context: grpc.aio.ServicerContext) -> CreateConferenceByUserResponse:
        async with grpc_errors(context), SessionFactory() as session:
            conference_service = ConferenceService(session)
            conference = await conference_service.create_conference_by_user(
                owner_id=request.owner_id, started_by_id=request.started_by_id, name=request.name,
                description=request.description if request.HasField("description") else "",
            )
            return CreateConferenceByUserResponse(conference=conference_response(conference))

    async def GetConferenceById(self, request: GetConferenceByIdRequest, context: grpc.aio.ServicerContext) -> GetConferenceByIdResponse:
        async with grpc_errors(context), SessionFactory() as session:
            conference_service = ConferenceService(session)
            conference = await conference_service.get_by_id(conference_id=request.conference_id)
            return GetConferenceByIdResponse(conference=conference_response(conference))

    async def GetActiveConferenceByShortId(self, request: GetActiveConferenceByShortIdRequest, context: grpc.aio.ServicerContext) -> GetActiveConferenceByShortIdResponse:
        async with grpc_errors(context), SessionFactory() as session:
            conference_service = ConferenceService(session)
            conference = await conference_service.get_active_by_short_id(short_id=request.short_id)
            return GetActiveConferenceByShortIdResponse(conference=conference_response(conference))

    async def UpdateConferenceName(self, request: UpdateConferenceNameRequest, context: grpc.aio.ServicerContext) -> UpdateConferenceNameResponse:
        async with grpc_errors(context), SessionFactory() as session:
            conference_service = ConferenceService(session)
            conference = await conference_service.update_name(
                user_id=request.user_id, conference_id=request.conference_id, name=request.name,
            )
            return UpdateConferenceNameResponse(conference=conference_response(conference))

    async def UpdateConferenceDescription(self, request: UpdateConferenceDescriptionRequest, context: grpc.aio.ServicerContext) -> UpdateConferenceDescriptionResponse:
        async with grpc_errors(context), SessionFactory() as session:
            conference_service = ConferenceService(session)
            conference = await conference_service.update_description(
                user_id=request.user_id, conference_id=request.conference_id,
                description=request.description,
            )
            return UpdateConferenceDescriptionResponse(conference=conference_response(conference))

    async def DeactivateConferenceByUser(self, request: DeactivateConferenceByUserRequest, context: grpc.aio.ServicerContext) -> DeactivateConferenceByUserResponse:
        async with grpc_errors(context), SessionFactory() as session:
            conference_service = ConferenceService(session)
            conference = await conference_service.deactivate_conference_by_user(user_id=request.user_id, conference_id=request.conference_id)
            return DeactivateConferenceByUserResponse(conference=conference_response(conference))

    async def GetJoinTokenToActiveConference(self, request: GetJoinTokenToActiveConferenceRequest, context: grpc.aio.ServicerContext) -> GetJoinTokenToActiveConferenceResponse:
        async with grpc_errors(context), SessionFactory() as session:
            conference_service = ConferenceService(session)
            connection = await conference_service.get_join_token_to_active_conference(
                user_id=request.user_id, user_name=request.user_name, short_id=request.short_id,
            )
            return GetJoinTokenToActiveConferenceResponse(connection=connection_details_response(connection))
