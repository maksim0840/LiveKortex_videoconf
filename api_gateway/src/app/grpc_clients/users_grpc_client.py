import grpc
from lk.users.v1.users_pb2 import RegisterUserRequest, RegisterUserResponse
from lk.users.v1.users_pb2_grpc import UsersServiceStub


class UsersGrpcClient:
    def __init__(self, channel: grpc.aio.Channel, *, timeout: float = 5.0) -> None:
        self.stub = UsersServiceStub(channel)
        self.timeout = timeout

    async def register_user(self, *, email: str, password: str, display_name: str) -> RegisterUserResponse:
        request = RegisterUserRequest(email=email, password=password, display_name=display_name)
        return await self.stub.RegisterUser(request, timeout=self.timeout)
