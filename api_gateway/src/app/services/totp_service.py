from app.grpc_clients import TotpGrpcClient
from app.schemas.auth_schemas import TokenPair
from app.schemas.totp_schemas import TotpConfirmation, TotpSetup
from app.services.serialization import parse_users_response


class TotpService:
    def __init__(self, client: TotpGrpcClient) -> None:
        self.client = client

    async def begin_setup(self, *, access_token: str, password: str) -> TotpSetup:
        response = await self.client.begin_setup(access_token=access_token, password=password)
        return parse_users_response(response, TotpSetup)

    async def confirm_setup(self, *, access_token: str, code: str) -> TotpConfirmation:
        response = await self.client.confirm_setup(access_token=access_token, code=code)
        return parse_users_response(response, TotpConfirmation)

    async def verify_login(self, *, challenge_token: str, code: str) -> TokenPair:
        response = await self.client.verify_login(challenge_token=challenge_token, code=code)
        return parse_users_response(response.tokens, TokenPair)

    async def disable(self, *, access_token: str, password: str, code: str) -> None:
        await self.client.disable(access_token=access_token, password=password, code=code)
