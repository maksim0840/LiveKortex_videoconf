from uuid import UUID

import grpc

from app.exceptions.security_exceptions import InvalidAccessTokenError
from app.services.session_service import SessionService


def bearer_access_token(context: grpc.aio.ServicerContext) -> str:
    values = [value for key, value in context.invocation_metadata() if key == "authorization"]
    if len(values) != 1 or not isinstance(values[0], str):
        raise InvalidAccessTokenError("User access token is required")
    parts = values[0].split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise InvalidAccessTokenError("User access token is required")
    return parts[1]


async def authenticated_user_id(context: grpc.aio.ServicerContext, session) -> UUID:
    claims = await SessionService(session).authenticate(access_token=bearer_access_token(context))
    if claims.subject_type != "user":
        raise InvalidAccessTokenError("User access token is required")
    return claims.subject_id
