from fastapi import APIRouter, Depends, FastAPI

from .auth_api import router as auth_router
from .conference_api import router as conference_router
from .dependencies import no_store
from .error_handling import register_error_handlers
from .totp_api import router as totp_router
from .users_api import router as users_router


def register_handlers(application: FastAPI) -> None:
    router = APIRouter(prefix="/api/v1", dependencies=[Depends(no_store)])
    router.include_router(users_router)
    router.include_router(auth_router)
    router.include_router(totp_router)
    router.include_router(conference_router)
    application.include_router(router)
    register_error_handlers(application)
