from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
import grpc
import uvicorn

from app.config.gateway_config import GatewaySettings
from app.config.users_config import UsersSettings
from app.config.livekit_config import LiveKitSettings
from app.grpc_clients import AuthGrpcClient, GuestsGrpcClient, TotpGrpcClient, UsersGrpcClient
from app.http_api import register_handlers
from app.services import AuthService, GuestService, TotpService, UserService
from app.services.conference_service import ConferenceService


def create_app(
    *, settings: GatewaySettings | None = None, users_settings: UsersSettings | None = None,
) -> FastAPI:
    settings = settings if settings is not None else GatewaySettings()
    users_settings = users_settings if users_settings is not None else UsersSettings()

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        async with grpc.aio.insecure_channel(users_settings.users_grpc_target) as channel:
            timeout = users_settings.users_grpc_timeout_seconds
            application.state.users_channel = channel
            application.state.user_service = UserService(UsersGrpcClient(channel, timeout=timeout))
            application.state.guest_service = GuestService(GuestsGrpcClient(channel, timeout=timeout))
            application.state.auth_service = AuthService(AuthGrpcClient(channel, timeout=timeout))
            application.state.totp_service = TotpService(TotpGrpcClient(channel, timeout=timeout))
            application.state.conference_service = ConferenceService(
                LiveKitSettings(), guest_service=application.state.guest_service,
                auth_service=application.state.auth_service,
            )
            yield

    application = FastAPI(title=settings.gateway_title, lifespan=lifespan)
    application.state.settings = settings
    register_handlers(application)
    return application


app = create_app()


if __name__ == "__main__":
    uvicorn.run(app, host=app.state.settings.gateway_host, port=app.state.settings.gateway_port)
