from uuid import UUID

from app.grpc_clients import GuestsGrpcClient
from app.schemas.guest_schemas import GuestAccess, GuestResponse
from app.services.serialization import parse_users_response


class GuestService:
    def __init__(self, client: GuestsGrpcClient) -> None:
        self.client = client

    async def create_guest(self, *, display_name: str, room_name: str) -> GuestAccess:
        response = await self.client.create_guest(display_name=display_name, room_name=room_name)
        return parse_users_response(response, GuestAccess)

    async def get_guest_by_id(self, *, guest_id: UUID) -> GuestResponse:
        response = await self.client.get_guest_by_id(guest_id=str(guest_id))
        return parse_users_response(response.guest, GuestResponse)
