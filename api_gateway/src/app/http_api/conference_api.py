from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.http_api.dependencies import get_conference_service, get_auth_service
from app.schemas.conference_schemas import (
    ConferenceConnectionDetails, ConferenceCreateRequest, ConferenceJoinTokenRequest, ConferenceResponse,
    ConferenceAndGuestCreateRequest, GuestConferenceResponse,
    ConferenceGuestJoinTokenRequest, GuestConferenceJoinResponse,
)
from app.services.conference_service import ConferenceService
from app.services import AuthService
from app.http_api.authentication import authenticate_token
from app.security.jwt_tokens import JwtTokenVerifier, get_token_verifier


router = APIRouter(prefix="/conferences", tags=["conferences"])


@router.post("/create-conference", response_model=ConferenceResponse, status_code=status.HTTP_201_CREATED,
             summary="Создать конференцию для существующего пользователя")
async def create_conference(
    data: ConferenceCreateRequest, service: Annotated[ConferenceService, Depends(get_conference_service)],
    verifier: Annotated[JwtTokenVerifier, Depends(get_token_verifier)],
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> ConferenceResponse:
    principal = await authenticate_token(data.access_token.get_secret_value(), verifier, auth_service)
    return await service.create_conference(principal=principal)


@router.post("/new-guest/create-conference", response_model=GuestConferenceResponse, status_code=status.HTTP_201_CREATED,
             summary="Создать конференцию и нового гостя")
async def create_conference_and_guest(
    data: ConferenceAndGuestCreateRequest,
    service: Annotated[ConferenceService, Depends(get_conference_service)],
) -> GuestConferenceResponse:
    return await service.create_conference_and_guest(display_name=data.display_name)


@router.post("/join-token", response_model=ConferenceConnectionDetails,
             summary="Выдать токен входа для существующего пользователя или гостя")
async def get_conference_join_token(
    data: ConferenceJoinTokenRequest, service: Annotated[ConferenceService, Depends(get_conference_service)],
    verifier: Annotated[JwtTokenVerifier, Depends(get_token_verifier)],
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> ConferenceConnectionDetails:
    principal = await authenticate_token(data.access_token.get_secret_value(), verifier, auth_service)
    return await service.get_join_token(room_name=data.room_name, principal=principal)


@router.post("/new-guest/join-token", response_model=GuestConferenceJoinResponse,
             summary="Создать нового гостя и выдать токены входа в существующую конференцию")
async def create_guest_and_get_join_token(
    data: ConferenceGuestJoinTokenRequest, service: Annotated[ConferenceService, Depends(get_conference_service)],
) -> GuestConferenceJoinResponse:
    return await service.create_guest_and_get_join_token(room_name=data.room_name, display_name=data.display_name)
