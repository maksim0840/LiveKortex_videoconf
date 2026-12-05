from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.http_api.dependencies import get_user_service
from app.schemas.user_schemas import UserRegisterRequest, UserResponse
from app.services import UserService


router = APIRouter(prefix="/auth", tags=["users"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register_user(
    data: UserRegisterRequest, service: Annotated[UserService, Depends(get_user_service)],
) -> UserResponse:
    return await service.register_user(
        email=str(data.email), password=data.password.get_secret_value(), display_name=data.display_name,
    )
