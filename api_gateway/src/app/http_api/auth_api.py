from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from app.http_api.dependencies import get_auth_service
from app.schemas.auth_schemas import (
    LogoutRequest, RefreshTokensRequest, TokenPair, TotpLoginChallenge, UserLoginRequest,
)
from app.services import AuthService


router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/login", response_model=TokenPair | TotpLoginChallenge)
async def login(data: UserLoginRequest, service: Annotated[AuthService, Depends(get_auth_service)]) -> TokenPair | TotpLoginChallenge:
    return await service.login(email=str(data.email), password=data.password.get_secret_value())


@router.post("/refresh", response_model=TokenPair)
async def refresh_tokens(data: RefreshTokensRequest, service: Annotated[AuthService, Depends(get_auth_service)]) -> TokenPair:
    return await service.refresh_tokens(refresh_token=data.refresh_token.get_secret_value())


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT, response_class=Response)
async def logout(data: LogoutRequest, service: Annotated[AuthService, Depends(get_auth_service)]) -> None:
    await service.logout(refresh_token=data.refresh_token.get_secret_value())
