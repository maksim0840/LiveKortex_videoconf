from app.grpc_clients import TotpGrpcClient
from app.schemas.auth_schemas import TokenPair
from app.schemas.totp_schemas import TotpConfirmation, TotpSetup
from app.services.error_handling import users_errors
from app.services.serialization import parse_response


class TotpService:
    def __init__(self, client: TotpGrpcClient) -> None:
        self.client = client

    async def begin_setup(self, *, access_token: str, password: str) -> TotpSetup:
        async with users_errors():
            response = await self.client.begin_setup(
                access_token=access_token, password=password,
            )
            return parse_response(response, TotpSetup)

    async def confirm_setup(self, *, access_token: str, code: str) -> TotpConfirmation:
        async with users_errors():
            response = await self.client.confirm_setup(access_token=access_token, code=code)
            return parse_response(response, TotpConfirmation)

    async def verify_login(self, *, challenge_token: str, code: str) -> TokenPair:
        async with users_errors():
            response = await self.client.verify_login(challenge_token=challenge_token, code=code)
            return parse_response(response.tokens, TokenPair)

    async def disable(self, *, access_token: str, password: str, code: str) -> None:
        async with users_errors():
            await self.client.disable(
                access_token=access_token, password=password, code=code,
            )
