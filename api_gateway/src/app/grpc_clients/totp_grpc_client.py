import grpc
from lk.users.v1.totp_pb2 import (
    BeginTotpSetupRequest, BeginTotpSetupResponse, ConfirmTotpSetupRequest, ConfirmTotpSetupResponse,
    DisableTotpRequest, DisableTotpResponse, VerifyTotpLoginRequest, VerifyTotpLoginResponse,
)
from lk.users.v1.totp_pb2_grpc import TotpServiceStub


class TotpGrpcClient:
    def __init__(self, channel: grpc.aio.Channel, *, timeout: float = 5.0) -> None:
        self.stub = TotpServiceStub(channel)
        self.timeout = timeout

    async def begin_setup(self, *, access_token: str, password: str) -> BeginTotpSetupResponse:
        request = BeginTotpSetupRequest(password=password)
        return await self.stub.BeginTotpSetup(
            request, timeout=self.timeout,
            metadata=(("authorization", f"Bearer {access_token}"),),
        )

    async def confirm_setup(self, *, access_token: str, code: str) -> ConfirmTotpSetupResponse:
        request = ConfirmTotpSetupRequest(code=code)
        return await self.stub.ConfirmTotpSetup(
            request, timeout=self.timeout,
            metadata=(("authorization", f"Bearer {access_token}"),),
        )

    async def verify_login(self, *, challenge_token: str, code: str) -> VerifyTotpLoginResponse:
        request = VerifyTotpLoginRequest(challenge_token=challenge_token, code=code)
        return await self.stub.VerifyTotpLogin(request, timeout=self.timeout)

    async def disable(self, *, access_token: str, password: str, code: str) -> DisableTotpResponse:
        request = DisableTotpRequest(password=password, code=code)
        return await self.stub.DisableTotp(
            request, timeout=self.timeout,
            metadata=(("authorization", f"Bearer {access_token}"),),
        )
