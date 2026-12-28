import grpc
from lk.users.v1.totp_pb2 import (
    BeginTotpSetupRequest, BeginTotpSetupResponse, ConfirmTotpSetupRequest, ConfirmTotpSetupResponse,
    DisableTotpRequest, DisableTotpResponse, VerifyTotpLoginRequest, VerifyTotpLoginResponse,
)
from lk.users.v1.totp_pb2_grpc import TotpServiceStub

from app.grpc_clients.error_handling import users_errors


# gRPC-клиент двухфакторной аутентификации TOTP в микросервисе users
class TotpGrpcClient:
    def __init__(self, channel: grpc.aio.Channel, *, timeout: float = 5.0) -> None:
        self.stub = TotpServiceStub(channel)
        self.timeout = timeout

    async def begin_setup(self, *, access_token: str, password: str) -> BeginTotpSetupResponse:
        async with users_errors():
            request = BeginTotpSetupRequest(access_token=access_token, password=password)
            return await self.stub.BeginTotpSetup(request, timeout=self.timeout)

    async def confirm_setup(self, *, access_token: str, code: str) -> ConfirmTotpSetupResponse:
        async with users_errors():
            request = ConfirmTotpSetupRequest(access_token=access_token, code=code)
            return await self.stub.ConfirmTotpSetup(request, timeout=self.timeout)

    async def verify_login(self, *, challenge_token: str, code: str) -> VerifyTotpLoginResponse:
        async with users_errors():
            request = VerifyTotpLoginRequest(challenge_token=challenge_token, code=code)
            return await self.stub.VerifyTotpLogin(request, timeout=self.timeout)

    async def disable(self, *, access_token: str, password: str, code: str) -> DisableTotpResponse:
        async with users_errors():
            request = DisableTotpRequest(access_token=access_token, password=password, code=code)
            return await self.stub.DisableTotp(request, timeout=self.timeout)
