from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.http_api.dependencies import get_conference_service, verified_access_token
from app.schemas.conference_schemas import (
    ConferenceCreateRequest, ConferenceDescriptionUpdateRequest, ConferenceDetails,
    ConferenceJoinDetails, ConferenceJoinTokenRequest, ConferenceNameUpdateRequest, ConferenceShortId,
)
from livekortex_common.security.jwt_token_decoder import AccessTokenClaims
from app.services.conference_service import ConferenceService


router = APIRouter(prefix="/conference", tags=["conference"])
VerifiedAccessToken = Annotated[AccessTokenClaims, Depends(verified_access_token)] # извлечь из http заголовка заголовок "Authorization" и обработать его через verified_access_token, получив в итоге AccessTokenClaims
Service = Annotated[ConferenceService, Depends(get_conference_service)]


@router.post("/create-conference", response_model=ConferenceDetails, status_code=status.HTTP_201_CREATED,
             summary="Создать конференцию")
async def create_conference(data: ConferenceCreateRequest, claims: VerifiedAccessToken, service: Service) -> ConferenceDetails:
    return await service.create_conference(principal=claims, name=data.name, description=data.description)


@router.get("/by-short-id/{short_id}", response_model=ConferenceDetails,
            summary="Получить активную конференцию по короткому идентификатору")
async def get_active_conference_by_short_id(
    short_id: ConferenceShortId, claims: VerifiedAccessToken, service: Service,
) -> ConferenceDetails:
    return await service.get_active_conference_by_short_id(principal=claims, short_id=short_id)


@router.post("/join-token", response_model=ConferenceJoinDetails,
             summary="Получить токен входа в активную конференцию")
async def get_join_token_to_active_conference(
    data: ConferenceJoinTokenRequest, claims: VerifiedAccessToken, service: Service,
) -> ConferenceJoinDetails:
    return await service.get_join_token_to_active_conference(principal=claims, short_id=data.short_id)


@router.get("/{conference_id}", response_model=ConferenceDetails, summary="Получить конференцию по UUID")
async def get_conference_by_id(conference_id: UUID, claims: VerifiedAccessToken, service: Service) -> ConferenceDetails:
    return await service.get_conference_by_id(principal=claims, conference_id=conference_id)


@router.patch("/{conference_id}/name", response_model=ConferenceDetails, summary="Изменить имя конференции")
async def update_conference_name(
    conference_id: UUID, data: ConferenceNameUpdateRequest, claims: VerifiedAccessToken, service: Service,
) -> ConferenceDetails:
    return await service.update_conference_name(principal=claims, conference_id=conference_id, name=data.name)


@router.patch("/{conference_id}/description", response_model=ConferenceDetails, summary="Изменить описание конференции")
async def update_conference_description(
    conference_id: UUID, data: ConferenceDescriptionUpdateRequest, claims: VerifiedAccessToken, service: Service,
) -> ConferenceDetails:
    return await service.update_conference_description(
        principal=claims, conference_id=conference_id, description=data.description,
    )


@router.post("/{conference_id}/deactivate", response_model=ConferenceDetails, summary="Деактивировать конференцию")
async def deactivate_conference(conference_id: UUID, claims: VerifiedAccessToken, service: Service) -> ConferenceDetails:
    return await service.deactivate_conference(principal=claims, conference_id=conference_id)
