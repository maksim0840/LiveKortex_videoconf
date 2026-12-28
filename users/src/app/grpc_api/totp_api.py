import grpc
from lk.users.v1.totp_pb2 import (
    BeginTotpSetupRequest, BeginTotpSetupResponse, ConfirmTotpSetupRequest, ConfirmTotpSetupResponse,
    DisableTotpRequest, DisableTotpResponse, VerifyTotpLoginRequest, VerifyTotpLoginResponse,
)
from lk.users.v1.totp_pb2_grpc import TotpServiceServicer

from app.database import SessionFactory
from app.services.session_service import SessionService
from livekortex_common.exceptions.security_exceptions import InvalidAccessTokenError
from app.grpc_api.error_handling import grpc_errors
from app.grpc_api.serialization import timestamp, token_pair_response
from app.services.auth_service import AuthService
from app.services.totp_service import TotpService


class TotpGrpcApi(TotpServiceServicer):

    async def BeginTotpSetup(self, request: BeginTotpSetupRequest, context: grpc.aio.ServicerContext) -> BeginTotpSetupResponse:
        async with grpc_errors(context), SessionFactory() as session:
            principal = await SessionService(session).authenticate(access_token=request.access_token)
            if principal.subject_type != "user":
                raise InvalidAccessTokenError("User access token is required")
            user_id = principal.subject_id
            totp_service = TotpService(session)
            result = await totp_service.begin_setup(user_id=user_id, password=request.password)
            return BeginTotpSetupResponse(provisioning_uri=result.provisioning_uri, secret=result.secret)

    async def ConfirmTotpSetup(self, request: ConfirmTotpSetupRequest, context: grpc.aio.ServicerContext) -> ConfirmTotpSetupResponse:
        async with grpc_errors(context), SessionFactory() as session:
            principal = await SessionService(session).authenticate(access_token=request.access_token)
            if principal.subject_type != "user":
                raise InvalidAccessTokenError("User access token is required")
            user_id = principal.subject_id
            totp_service = TotpService(session)
            result = await totp_service.confirm_setup(user_id=user_id, code=request.code)
            return ConfirmTotpSetupResponse(
                two_factor_enabled=result.two_factor_enabled, confirmed_at=timestamp(result.confirmed_at),
            )

    async def VerifyTotpLogin(self, request: VerifyTotpLoginRequest, context: grpc.aio.ServicerContext) -> VerifyTotpLoginResponse:
        async with grpc_errors(context), SessionFactory() as session:
            auth_service = AuthService(session)
            tokens = await auth_service.verify_totp_login(challenge_token=request.challenge_token, code=request.code)
            return VerifyTotpLoginResponse(tokens=token_pair_response(tokens))

    async def DisableTotp(self, request: DisableTotpRequest, context: grpc.aio.ServicerContext) -> DisableTotpResponse:
        async with grpc_errors(context), SessionFactory() as session:
            principal = await SessionService(session).authenticate(access_token=request.access_token)
            if principal.subject_type != "user":
                raise InvalidAccessTokenError("User access token is required")
            user_id = principal.subject_id
            totp_service = TotpService(session)
            await totp_service.disable(user_id=user_id, password=request.password, code=request.code)
            return DisableTotpResponse()
