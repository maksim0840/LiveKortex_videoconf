from dataclasses import dataclass
from datetime import datetime, timezone
from math import isfinite
from typing import Literal
from uuid import UUID

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPublicKey

from livekortex_common.config.token_config import TokenSettings

from livekortex_common.exceptions.security_exceptions import InvalidAccessTokenError


# Содержимое JWT токена общего пользования
@dataclass(frozen=True)
class AccessTokenClaims:
    subject_id: UUID
    subject_type: Literal["user", "guest"]
    role: str
    session_id: UUID
    expires_at: datetime
    authentication_methods: tuple[str, ...] = ()
    room_name: str | None = None

# Валидация и чтение JWT токенов
class JwtTokenDecoder:

    def __init__(self) -> None:
        settings = TokenSettings()
        # Загружаем публичный RSA ключ
        try:
            key = serialization.load_pem_public_key(settings.jwt_public_key.encode()) # загружаем ключ из pem формата
        except (ValueError, TypeError) as error:
            raise ValueError("Invalid JWT public key") from error
        if not isinstance(key, RSAPublicKey) or key.key_size < 2048:
            raise ValueError("JWT verification requires an RSA public key of at least 2048 bits")
        self.public_key_pem = settings.jwt_public_key.encode() # преобразуем PEM формат ключа в байты
        # Издатель ключа (для проверки подписи)
        self.issuer = settings.jwt_issuer
        # Получатель JWT доступа к API приложения
        self.audience = settings.jwt_access_audience

    # Проверяем информацию JWT токена общего назначения и декодируем его содержимое
    def decode_access_token(self, token: str) -> AccessTokenClaims:
        try:
            claims = decode_claims(
                token, public_key_pem=self.public_key_pem, issuer=self.issuer, audience=self.audience,
                token_use="access", token_type="JWT",
                required=["subject_type", "role", "sid"],
            )
            if claims["subject_type"] not in ("user", "guest"):
                raise ValueError("Invalid subject type")
            if not isinstance(claims["role"], str) or not claims["role"]:
                raise ValueError("Invalid role")
            methods = claims.get("amr", [])
            if not isinstance(methods, list) or any(not isinstance(item, str) or not item for item in methods):
                raise ValueError("Invalid authentication methods")
            room_name = claims.get("room_name")
            if "room_name" in claims and (not isinstance(room_name, str) or not room_name):
                raise ValueError("Invalid room name")
            return AccessTokenClaims(
                subject_id=UUID(claims["sub"]), subject_type=claims["subject_type"],
                role=claims["role"], session_id=UUID(claims["sid"]),
                expires_at=datetime.fromtimestamp(claims["exp"], timezone.utc),
                authentication_methods=tuple(methods), room_name=room_name,
            )
        except (jwt.InvalidTokenError, ValueError, TypeError, KeyError, AttributeError, OverflowError, OSError) as error:
            raise InvalidAccessTokenError("Invalid access token") from error


# Общие проверки токенов
def decode_claims(
    token: str, *,
    public_key_pem: bytes, issuer: str, audience: str,
    token_use: str, token_type: str, required: list[str],
) -> dict:
    # Проверяем подпись по публичному ключу алгоритма RS256, издателя, получателя и сроки действия
    claims = jwt.decode(
        token, public_key_pem, algorithms=["RS256"], audience=audience, issuer=issuer,
        options={
            "require": ["sub", "iss", "aud", "iat", "nbf", "exp", "jti", "token_use", *required], # обязательные поля
            "strict_aud": True, # формат получателя
        },
    )
    # Проверяем назначение токена, формат UUID и корректность временных полей
    if jwt.get_unverified_header(token).get("typ") != token_type or claims["token_use"] != token_use:
        raise ValueError("Unexpected token type")
    UUID(claims["sub"])
    UUID(claims["jti"])
    for field in ("iat", "nbf", "exp"):
        value = claims[field]
        if type(value) not in (int, float) or not isfinite(value):
            raise ValueError("Invalid token timestamp")
        datetime.fromtimestamp(value, timezone.utc)
    if claims["exp"] <= claims["iat"] or claims["exp"] <= claims["nbf"]:
        raise ValueError("Invalid token lifetime")
    return claims
