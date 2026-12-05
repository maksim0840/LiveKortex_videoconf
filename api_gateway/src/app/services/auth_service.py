from app.exceptions.service_exceptions import InvalidUsersResponseError
from app.grpc_clients import AuthGrpcClient
from app.schemas.auth_schemas import TokenPair, TotpLoginChallenge
from app.services.error_handling import users_errors
from app.services.serialization import parse_response
from app.schemas.auth_schemas import ActiveSessionResponse
from app.security.jwt_tokens import AuthenticatedPrincipal


class AuthService:
    def __init__(self, client: AuthGrpcClient) -> None:
        self.client = client

    async def authenticate(self, *, access_token: str) -> AuthenticatedPrincipal:
        async with users_errors():
            response = await self.client.authenticate(access_token=access_token)
            data = parse_response(response, ActiveSessionResponse)
            return AuthenticatedPrincipal(
                subject_id=data.subject_id, subject_type=data.subject_type, session_id=data.session_id,
                role=data.role, expires_at=data.expires_at, room_name=data.room_name or None,
                display_name=data.display_name,
            )

    async def login(self, *, email: str, password: str) -> TokenPair | TotpLoginChallenge:
        async with users_errors():
            response = await self.client.login(email=email, password=password)
            result = response.WhichOneof("result")
            if result == "tokens":
                return parse_response(response.tokens, TokenPair)
            if result == "totp_challenge":
                return parse_response(response.totp_challenge, TotpLoginChallenge)
            raise InvalidUsersResponseError("Invalid Users service response")

    async def refresh_tokens(self, *, refresh_token: str) -> TokenPair:
        async with users_errors():
            response = await self.client.refresh_tokens(refresh_token=refresh_token)
            return parse_response(response.tokens, TokenPair)

    async def logout(self, *, refresh_token: str) -> None:
        async with users_errors():
            await self.client.logout(refresh_token=refresh_token)
