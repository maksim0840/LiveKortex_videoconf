from app.exceptions.service_exceptions import InvalidUsersResponseError
from app.grpc_clients import AuthGrpcClient
from app.schemas.auth_schemas import ActiveSessionResponse, TokenPair, TotpLoginChallenge
from app.services.serialization import parse_users_response


class AuthService:
    def __init__(self, client: AuthGrpcClient) -> None:
        self.client = client

    async def authenticate(self, *, access_token: str) -> ActiveSessionResponse:
        response = await self.client.authenticate(access_token=access_token)
        return parse_users_response(response, ActiveSessionResponse)

    async def login(self, *, email: str, password: str) -> TokenPair | TotpLoginChallenge:
        response = await self.client.login(email=email, password=password)
        result = response.WhichOneof("result")
        if result == "tokens":
            return parse_users_response(response.tokens, TokenPair)
        if result == "totp_challenge":
            return parse_users_response(response.totp_challenge, TotpLoginChallenge)
        raise InvalidUsersResponseError("Invalid Users service response")

    async def refresh_tokens(self, *, refresh_token: str) -> TokenPair:
        response = await self.client.refresh_tokens(refresh_token=refresh_token)
        return parse_users_response(response.tokens, TokenPair)

    async def logout(self, *, refresh_token: str) -> None:
        await self.client.logout(refresh_token=refresh_token)
