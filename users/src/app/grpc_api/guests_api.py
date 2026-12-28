import grpc
from lk.users.v1.guests_pb2 import CreateGuestRequest, CreateGuestResponse, GetGuestByIdRequest, GetGuestByIdResponse
from lk.users.v1.guests_pb2_grpc import GuestsServiceServicer

from app.database import SessionFactory
from app.grpc_api.error_handling import grpc_errors
from app.grpc_api.serialization import guest_response, token_pair_response
from app.services.guest_service import GuestService
from app.services.auth_service import AuthService


class GuestsGrpcApi(GuestsServiceServicer):

    async def CreateGuest(self, request: CreateGuestRequest, context: grpc.aio.ServicerContext) -> CreateGuestResponse:
        async with grpc_errors(context), SessionFactory() as session:
            guest_service = GuestService(session)
            auth_service = AuthService(session)

            guest = await guest_service.create_guest(
                display_name=request.display_name, room_name=request.room_name,
            )
            tokens = await auth_service.create_guest_session(guest_id=guest.id)
            return CreateGuestResponse(guest=guest_response(guest), tokens=token_pair_response(tokens))

    async def GetGuestById(self, request: GetGuestByIdRequest, context: grpc.aio.ServicerContext) -> GetGuestByIdResponse:
        async with grpc_errors(context), SessionFactory() as session:
            guest_service = GuestService(session)
            guest = await guest_service.get_guest_by_id(guest_id=request.guest_id)
            return GetGuestByIdResponse(guest=guest_response(guest))
