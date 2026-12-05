from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from app.http_api.authentication import user_access_token
from app.http_api.dependencies import get_totp_service
from app.schemas.auth_schemas import TokenPair
from app.schemas.totp_schemas import (
    BeginTotpSetupRequest, ConfirmTotpSetupRequest, DisableTotpRequest,
    TotpConfirmation, TotpSetup, VerifyTotpLoginRequest,
)
from app.services import TotpService


router = APIRouter(prefix="/auth/totp", tags=["totp"])


@router.post("/setup", response_model=TotpSetup)
async def begin_setup(
    data: BeginTotpSetupRequest, token: Annotated[str, Depends(user_access_token)],
    service: Annotated[TotpService, Depends(get_totp_service)],
) -> TotpSetup:
    return await service.begin_setup(access_token=token, password=data.password.get_secret_value())


@router.post("/confirm", response_model=TotpConfirmation)
async def confirm_setup(
    data: ConfirmTotpSetupRequest, token: Annotated[str, Depends(user_access_token)],
    service: Annotated[TotpService, Depends(get_totp_service)],
) -> TotpConfirmation:
    return await service.confirm_setup(access_token=token, code=data.code)


@router.post("/verify", response_model=TokenPair)
async def verify_login(
    data: VerifyTotpLoginRequest, service: Annotated[TotpService, Depends(get_totp_service)],
) -> TokenPair:
    return await service.verify_login(challenge_token=data.challenge_token.get_secret_value(), code=data.code)


@router.post("/disable", status_code=status.HTTP_204_NO_CONTENT, response_class=Response)
async def disable(
    data: DisableTotpRequest, token: Annotated[str, Depends(user_access_token)],
    service: Annotated[TotpService, Depends(get_totp_service)],
) -> None:
    await service.disable(access_token=token, password=data.password.get_secret_value(), code=data.code)
