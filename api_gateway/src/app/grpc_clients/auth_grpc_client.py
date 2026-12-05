import grpc
from lk.users.v1.auth_pb2 import (
    LogoutRequest, LogoutResponse, RefreshTokensRequest, RefreshTokensResponse,
    UserLoginRequest, UserLoginResponse,
)
from lk.users.v1.auth_pb2_grpc import AuthServiceStub
from lk.users.v1.auth_pb2 import AuthenticateRequest, AuthenticateResponse


class AuthGrpcClient:
    def __init__(self, channel: grpc.aio.Channel, *, timeout: float = 5.0) -> None:
        self.stub = AuthServiceStub(channel)
        self.timeout = timeout

    async def authenticate(self, *, access_token: str) -> AuthenticateResponse:
        return await self.stub.Authenticate(
            AuthenticateRequest(), timeout=self.timeout,
            metadata=(("authorization", f"Bearer {access_token}"),),
        )

    async def login(self, *, email: str, password: str) -> UserLoginResponse:
        request = UserLoginRequest(email=email, password=password)
        return await self.stub.Login(request, timeout=self.timeout)

    async def refresh_tokens(self, *, refresh_token: str) -> RefreshTokensResponse:
        request = RefreshTokensRequest(refresh_token=refresh_token)
        return await self.stub.RefreshTokens(request, timeout=self.timeout)

    async def logout(self, *, refresh_token: str) -> LogoutResponse:
        request = LogoutRequest(refresh_token=refresh_token)
        return await self.stub.Logout(request, timeout=self.timeout)
