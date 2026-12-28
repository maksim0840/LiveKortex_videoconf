import grpc
from lk.users.v1.auth_pb2 import (
    AuthenticateRequest, AuthenticateResponse,
    LogoutRequest, LogoutResponse, RefreshTokensRequest, RefreshTokensResponse,
    UserLoginRequest, UserLoginResponse,
)
from lk.users.v1.auth_pb2_grpc import AuthServiceStub

from app.grpc_clients.error_handling import users_errors


# gRPC-клиент авторизации и управления сессиями в микросервисе users
class AuthGrpcClient:
    def __init__(self, channel: grpc.aio.Channel, *, timeout: float = 5.0) -> None:
        self.stub = AuthServiceStub(channel)
        self.timeout = timeout

    async def authenticate(self, *, access_token: str) -> AuthenticateResponse:
        async with users_errors():
            request = AuthenticateRequest(access_token=access_token)
            return await self.stub.Authenticate(request, timeout=self.timeout)

    async def login(self, *, email: str, password: str) -> UserLoginResponse:
        async with users_errors():
            request = UserLoginRequest(email=email, password=password)
            return await self.stub.Login(request, timeout=self.timeout)

    async def refresh_tokens(self, *, refresh_token: str) -> RefreshTokensResponse:
        async with users_errors():
            request = RefreshTokensRequest(refresh_token=refresh_token)
            return await self.stub.RefreshTokens(request, timeout=self.timeout)

    async def logout(self, *, refresh_token: str) -> LogoutResponse:
        async with users_errors():
            request = LogoutRequest(refresh_token=refresh_token)
            return await self.stub.Logout(request, timeout=self.timeout)
