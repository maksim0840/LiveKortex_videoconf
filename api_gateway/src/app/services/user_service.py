from app.exceptions.service_exceptions import AlreadyExistsError, EmailAlreadyRegisteredError
from app.grpc_clients import UsersGrpcClient
from app.schemas.user_schemas import UserResponse
from app.services.error_handling import users_errors
from app.services.serialization import parse_response


class UserService:
    def __init__(self, client: UsersGrpcClient) -> None:
        self.client = client

    async def register_user(self, *, email: str, password: str, display_name: str) -> UserResponse:
        try:
            async with users_errors():
                response = await self.client.register_user(
                    email=email, password=password, display_name=display_name,
                )
                return parse_response(response.user, UserResponse)
        except AlreadyExistsError as error:
            raise EmailAlreadyRegisteredError("A user with this email is already registered") from error
