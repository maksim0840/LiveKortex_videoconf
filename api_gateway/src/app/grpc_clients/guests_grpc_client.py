import grpc
from lk.users.v1.guests_pb2 import CreateGuestRequest, CreateGuestResponse
from lk.users.v1.guests_pb2_grpc import GuestsServiceStub


class GuestsGrpcClient:
    def __init__(self, channel: grpc.aio.Channel, *, timeout: float = 5.0) -> None:
        self.stub = GuestsServiceStub(channel)
        self.timeout = timeout

    async def create_guest(self, *, display_name: str, room_name: str) -> CreateGuestResponse:
        request = CreateGuestRequest(display_name=display_name, room_name=room_name)
        return await self.stub.CreateGuest(request, timeout=self.timeout)
