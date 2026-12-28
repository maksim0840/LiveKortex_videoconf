from typing import Annotated

from fastapi import Depends, HTTPException, Request, Response, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from livekortex_common.security.jwt_token_decoder import AccessTokenClaims, JwtTokenDecoder
from livekortex_common.exceptions.security_exceptions import InvalidAccessTokenError

from app.exceptions.service_exceptions import AuthenticationError, PermissionDeniedError
from app.services import AuthService, TotpService, UserService
from app.services.conference_service import ConferenceService


bearer = HTTPBearer(auto_error=False)


def get_conference_service(request: Request) -> ConferenceService:
    return request.app.state.conference_service


def get_user_service(request: Request) -> UserService:
    return request.app.state.user_service


def get_auth_service(request: Request) -> AuthService:
    return request.app.state.auth_service


def get_totp_service(request: Request) -> TotpService:
    return request.app.state.totp_service


def no_store(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"


def get_token_decoder(request: Request) -> JwtTokenDecoder:
    return request.app.state.token_decoder


# Первый уровень: Функция, требуящая получения браузерного заголовка авторизации со значением bearer: "Authorization: Bearer <JWT>"
def raw_access_token(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]) -> str:
    # Проверяем наличие токена и корректность формата токена
    if credentials is not None:
        token = credentials.credentials
        if (credentials.scheme.lower() == "bearer" and token and len(token) <= 4096
            and token.isascii() and not any(character.isspace() for character in token)):
            return token
    # Если заголовка авторизации нет или токен Bearer некорректен
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="User access token is required",
        headers={"WWW-Authenticate": "Bearer"},
    )


# Второй уровень: Функция, требуящая получения браузерного токена доступа с логически проверенными полями и зампаленными в удобную структуру
async def verified_access_token(
    token: Annotated[str, Depends(raw_access_token)],   # токен доступа
    decoder: Annotated[JwtTokenDecoder, Depends(get_token_decoder)],    # декодер для проверки + маппинга токена доступа в структуру
) -> AccessTokenClaims:
    try:
        return decoder.decode_access_token(token)
    except InvalidAccessTokenError:
        raise AuthenticationError("Invalid or expired access token") from None


# Третий уровень: Функция, требующая проверенного и разобранного токена доступа с ролью guest
async def guest_access_token(
    token: Annotated[str, Depends(raw_access_token)],
    principal: Annotated[AccessTokenClaims, Depends(verified_access_token)],
) -> str:
    if principal.role != "guest":
        raise PermissionDeniedError("Guest access required")
    return token


# Третий уровень: Функция, требующая проверенного и разобранного токена доступа с ролью user
async def user_access_token(
    token: Annotated[str, Depends(raw_access_token)],
    principal: Annotated[AccessTokenClaims, Depends(verified_access_token)],
) -> str:
    if principal.role != "user":
        raise PermissionDeniedError("User access required")
    return token
