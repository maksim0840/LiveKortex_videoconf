from dataclasses import dataclass
from datetime import datetime, timezone
from functools import lru_cache
from math import isfinite
from uuid import UUID

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPublicKey
import jwt

from app.config.token_config import TokenSettings
from app.exceptions.service_exceptions import AuthenticationError, AuthenticationConfigurationError


@dataclass(frozen=True)
class AuthenticatedPrincipal:
    subject_id: UUID
    subject_type: str
    session_id: UUID
    role: str
    expires_at: datetime
    room_name: str | None = None
    display_name: str = ""


class JwtTokenVerifier:
    def __init__(self, settings: TokenSettings) -> None:
        try:
            key = serialization.load_pem_public_key(settings.jwt_public_key.encode())
            if not isinstance(key, RSAPublicKey) or key.key_size < 2048:
                raise ValueError()
        except (OSError, ValueError, TypeError):
            raise AuthenticationConfigurationError("JWT verification key is not configured") from None
        self.key = key
        self.issuer = settings.jwt_issuer
        self.audience = settings.jwt_access_audience

    def verify(self, token: str) -> AuthenticatedPrincipal:
        try:
            claims = jwt.decode(
                token, self.key, algorithms=["RS256"], issuer=self.issuer, audience=self.audience,
                options={"require": ["sub", "sid", "jti", "iss", "aud", "iat", "nbf", "exp",
                                     "subject_type", "role", "token_use"], "strict_aud": True},
            )
            if jwt.get_unverified_header(token).get("typ") != "JWT" or claims["token_use"] != "access":
                raise ValueError()
            if claims["subject_type"] not in ("user", "guest") or not isinstance(claims["role"], str) or not claims["role"]:
                raise ValueError()
            for name in ("iat", "nbf", "exp"):
                if type(claims[name]) not in (int, float) or not isfinite(claims[name]):
                    raise ValueError()
            if claims["exp"] <= max(claims["iat"], claims["nbf"]):
                raise ValueError()
            UUID(claims["jti"])
            room = claims.get("room_name")
            if room is not None and (not isinstance(room, str) or not room):
                raise ValueError()
            if claims["subject_type"] == "guest" and not room:
                raise ValueError()
            return AuthenticatedPrincipal(
                subject_id=UUID(claims["sub"]), subject_type=claims["subject_type"],
                session_id=UUID(claims["sid"]), role=claims["role"],
                expires_at=datetime.fromtimestamp(claims["exp"], timezone.utc), room_name=room,
            )
        except (jwt.InvalidTokenError, ValueError, TypeError, KeyError, AttributeError, OverflowError, OSError):
            raise AuthenticationError("Invalid or expired access token") from None


@lru_cache(maxsize=1)
def get_token_verifier() -> JwtTokenVerifier:
    return JwtTokenVerifier(TokenSettings())
