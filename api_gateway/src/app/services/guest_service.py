from app.grpc_clients import GuestsGrpcClient
from app.schemas.guest_schemas import GuestAccess
from app.services.error_handling import users_errors
from app.services.serialization import parse_response


class GuestService:
    def __init__(self, client: GuestsGrpcClient) -> None:
        self.client = client

    async def create_guest(self, *, display_name: str, room_name: str) -> GuestAccess:
        async with users_errors():
            response = await self.client.create_guest(display_name=display_name, room_name=room_name)
            return parse_response(response, GuestAccess)
