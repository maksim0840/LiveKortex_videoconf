import grpc
from lk.users.v1.auth_pb2 import (
    LogoutRequest, LogoutResponse, RefreshTokensRequest, RefreshTokensResponse,
    UserLoginRequest, UserLoginResponse,
)
from lk.users.v1.auth_pb2_grpc import AuthServiceServicer

from app.database import SessionFactory
from app.grpc_api.error_handling import grpc_errors
from app.grpc_api.serialization import token_pair_response, totp_challenge_response
from app.services.auth_service import AuthService, TokenPair, TotpLoginChallenge
from app.services.session_service import SessionService
from app.grpc_api.authentication import bearer_access_token
from app.grpc_api.serialization import timestamp
from lk.users.v1.auth_pb2 import AuthenticateRequest, AuthenticateResponse


class AuthGrpcApi(AuthServiceServicer):

    async def Authenticate(self, request: AuthenticateRequest, context: grpc.aio.ServicerContext) -> AuthenticateResponse:
        async with grpc_errors(context), SessionFactory() as session:
            principal = await SessionService(session).authenticate(access_token=bearer_access_token(context))
            return AuthenticateResponse(
                subject_id=str(principal.subject_id), subject_type=principal.subject_type,
                session_id=str(principal.session_id), role=principal.role,
                expires_at=timestamp(principal.expires_at), room_name=principal.room_name,
                display_name=principal.display_name,
            )

    async def Login(self, request: UserLoginRequest, context: grpc.aio.ServicerContext) -> UserLoginResponse:
        async with grpc_errors(context), SessionFactory() as session:
            auth_service = AuthService(session)
            result = await auth_service.login(email=request.email, password=request.password)
            if isinstance(result, TokenPair):
                return UserLoginResponse(tokens=token_pair_response(result))
            if isinstance(result, TotpLoginChallenge):
                return UserLoginResponse(totp_challenge=totp_challenge_response(result))
            raise TypeError("Unexpected login result")

    async def RefreshTokens(self, request: RefreshTokensRequest, context: grpc.aio.ServicerContext) -> RefreshTokensResponse:
        async with grpc_errors(context), SessionFactory() as session:
            auth_service = AuthService(session)
            tokens = await auth_service.refresh_tokens(refresh_token=request.refresh_token)
            return RefreshTokensResponse(tokens=token_pair_response(tokens))

    async def Logout(self, request: LogoutRequest, context: grpc.aio.ServicerContext) -> LogoutResponse:
        async with grpc_errors(context), SessionFactory() as session:
            auth_service = AuthService(session)
            await auth_service.logout(refresh_token=request.refresh_token)
            return LogoutResponse()
