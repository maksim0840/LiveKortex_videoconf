from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
import grpc
import uvicorn
from livekortex_common.security.jwt_token_decoder import JwtTokenDecoder

from app.config.gateway_config import GatewaySettings
from app.config.users_config import UsersSettings
from app.config.conference_config import ConferenceSettings
from app.grpc_clients import ConferenceGrpcClient
from app.services import ConferenceService
from app.grpc_clients import AuthGrpcClient, GuestsGrpcClient, TotpGrpcClient, UsersGrpcClient
from app.http_api import register_handlers
from app.services import AuthService, GuestService, TotpService, UserService


def create_app(
    *, settings: GatewaySettings | None = None, users_settings: UsersSettings | None = None,
    conference_settings: ConferenceSettings | None = None,
) -> FastAPI:
    settings = settings if settings is not None else GatewaySettings()
    users_settings = users_settings if users_settings is not None else UsersSettings()
    conference_settings = conference_settings if conference_settings is not None else ConferenceSettings()

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        async with (
            grpc.aio.insecure_channel(users_settings.users_grpc_target) as channel,
            grpc.aio.insecure_channel(conference_settings.conference_grpc_target) as conference_channel,
        ):
            application.state.token_decoder = JwtTokenDecoder()
            timeout = users_settings.users_grpc_timeout_seconds
            application.state.users_channel = channel
            application.state.user_service = UserService(UsersGrpcClient(channel, timeout=timeout))
            application.state.guest_service = GuestService(GuestsGrpcClient(channel, timeout=timeout))
            application.state.auth_service = AuthService(AuthGrpcClient(channel, timeout=timeout))
            application.state.totp_service = TotpService(TotpGrpcClient(channel, timeout=timeout))
            application.state.conference_channel = conference_channel
            application.state.conference_service = ConferenceService(
                ConferenceGrpcClient(conference_channel, timeout=conference_settings.conference_grpc_timeout_seconds),
                user_service=application.state.user_service, guest_service=application.state.guest_service,
            )
            yield

    application = FastAPI(title=settings.gateway_title, lifespan=lifespan)
    application.state.settings = settings
    register_handlers(application)
    return application


app = create_app()


if __name__ == "__main__":
    uvicorn.run(app, host=app.state.settings.gateway_host, port=app.state.settings.gateway_port)
