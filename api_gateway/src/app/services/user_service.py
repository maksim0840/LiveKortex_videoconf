from uuid import UUID

from app.exceptions.service_exceptions import AlreadyExistsError, EmailAlreadyRegisteredError
from app.grpc_clients import UsersGrpcClient
from app.schemas.user_schemas import UserResponse
from app.services.serialization import parse_users_response


class UserService:
    def __init__(self, client: UsersGrpcClient) -> None:
        self.client = client

    async def register_user(self, *, email: str, password: str, display_name: str) -> UserResponse:
        try:
            response = await self.client.register_user(email=email, password=password, display_name=display_name)
            return parse_users_response(response.user, UserResponse)
        except AlreadyExistsError as error:
            raise EmailAlreadyRegisteredError("A user with this email is already registered") from error

    async def get_user_by_id(self, *, user_id: UUID) -> UserResponse:
        response = await self.client.get_user_by_id(user_id=str(user_id))
        return parse_users_response(response.user, UserResponse)
