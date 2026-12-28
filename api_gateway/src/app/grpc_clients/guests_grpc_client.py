import grpc
from lk.users.v1.guests_pb2 import (
    CreateGuestRequest, CreateGuestResponse, GetGuestByIdRequest, GetGuestByIdResponse,
)
from lk.users.v1.guests_pb2_grpc import GuestsServiceStub

from app.grpc_clients.error_handling import users_errors


# gRPC-клиент создания гостей в микросервисе users
class GuestsGrpcClient:
    def __init__(self, channel: grpc.aio.Channel, *, timeout: float = 5.0) -> None:
        self.stub = GuestsServiceStub(channel)
        self.timeout = timeout

    async def create_guest(self, *, display_name: str, room_name: str) -> CreateGuestResponse:
        async with users_errors():
            request = CreateGuestRequest(display_name=display_name, room_name=room_name)
            return await self.stub.CreateGuest(request, timeout=self.timeout)

    async def get_guest_by_id(self, *, guest_id: str) -> GetGuestByIdResponse:
        async with users_errors():
            request = GetGuestByIdRequest(guest_id=guest_id)
            return await self.stub.GetGuestById(request, timeout=self.timeout)
