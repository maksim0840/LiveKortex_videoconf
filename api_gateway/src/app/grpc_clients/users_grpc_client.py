import grpc
from lk.users.v1.users_pb2 import (
    GetUserByIdRequest, GetUserByIdResponse, RegisterUserRequest, RegisterUserResponse,
)
from lk.users.v1.users_pb2_grpc import UsersServiceStub

from app.grpc_clients.error_handling import users_errors


# gRPC-клиент регистрации пользователей в микросервисе users
class UsersGrpcClient:
    def __init__(self, channel: grpc.aio.Channel, *, timeout: float = 5.0) -> None:
        self.stub = UsersServiceStub(channel)
        self.timeout = timeout

    async def register_user(self, *, email: str, password: str, display_name: str) -> RegisterUserResponse:
        async with users_errors():
            request = RegisterUserRequest(email=email, password=password, display_name=display_name)
            return await self.stub.RegisterUser(request, timeout=self.timeout)

    async def get_user_by_id(self, *, user_id: str) -> GetUserByIdResponse:
        async with users_errors():
            request = GetUserByIdRequest(user_id=user_id)
            return await self.stub.GetUserById(request, timeout=self.timeout)
