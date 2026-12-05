from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from app.http_api.dependencies import get_auth_service
from app.services import AuthService
from app.security.jwt_tokens import AuthenticatedPrincipal, JwtTokenVerifier, get_token_verifier
from app.exceptions.service_exceptions import AuthenticationError, PermissionDeniedError


bearer = HTTPBearer(auto_error=False)


async def authenticate_token(token: str, verifier: JwtTokenVerifier, service: AuthService) -> AuthenticatedPrincipal:
    signed = verifier.verify(token)
    active = await service.authenticate(access_token=token)
    if (signed.subject_id, signed.subject_type, signed.session_id) != (active.subject_id, active.subject_type, active.session_id):
        raise AuthenticationError("Session owner mismatch")
    return active


def access_token(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]) -> str:
    if credentials is not None:
        token = credentials.credentials
        if (credentials.scheme.lower() == "bearer" and token and len(token) <= 4096
                and token.isascii() and not any(character.isspace() for character in token)):
            return token
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="User access token is required",
        headers={"WWW-Authenticate": "Bearer"},
    )


async def user_access_token(
    token: Annotated[str, Depends(access_token)],
    verifier: Annotated[JwtTokenVerifier, Depends(get_token_verifier)],
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> str:
    principal = await authenticate_token(token, verifier, service)
    if principal.subject_type != "user":
        raise PermissionDeniedError("User access required")
    return token
