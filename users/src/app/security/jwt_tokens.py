from dataclasses import dataclass
from datetime import datetime, timezone
from functools import lru_cache
from hashlib import sha256
import secrets
from math import isfinite
from typing import Literal
from uuid import UUID, uuid4

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPrivateKey
import jwt

from app.config.token_config import TokenSettings
from app.exceptions.security_exceptions import InvalidAccessTokenError, InvalidTotpChallengeError


def generate_refresh_token() -> str:
    return secrets.token_urlsafe(32)


def hash_refresh_token(token: str) -> str:
    return sha256(token.encode()).hexdigest()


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


# Содержимое JWT токена для TOTP авторизации
@dataclass(frozen=True)
class TotpChallengeClaims:
    user_id: UUID
    expires_at: datetime
    credential_version: str
    last_used_step: int | None


# Выпуск и чтение JWT токенов
class JwtTokenIssuer:
    def __init__(self, settings: TokenSettings) -> None:
        # Загружаем приватный RSA ключ
        if settings.jwt_private_key is None:
            raise ValueError("JWT private key is not configured")
        try:
            key = serialization.load_pem_private_key(
                settings.jwt_private_key.get_secret_value().encode(), password=None,
            )
        except (ValueError, TypeError) as error:
            raise ValueError("Invalid JWT private key") from error
        if not isinstance(key, RSAPrivateKey) or key.key_size < 2048:
            raise ValueError("JWT signing requires an RSA private key of at least 2048 bits")

        self._private_key = key
        # Извлекаем публичный RSA ключ из приватного
        self.public_key_pem = key.public_key().public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo,
        )
        # Издатель ключа (для проверки подписи)
        self.issuer = settings.jwt_issuer
        # Получатель JWT доступа к API приложения
        self.access_audience = settings.jwt_access_audience
        # Получатель временного JWT для завершения входа с TOTP
        self.totp_audience = settings.jwt_totp_audience


    # Выпускаем JWT токен общего пользования
    def issue_access_token(
        self, *, subject_id: UUID, subject_type: str, role: str, session_id: UUID,
        issued_at: datetime, expires_at: datetime, room_name: str | None = None,
        authentication_methods: list[str] | None = None,
    ) -> str:
        # Задаём данные для токена: id пользователя, роль и служебную информацию jwt токена
        claims = {
            "sub": str(subject_id), "subject_type": subject_type, "role": role,
            "sid": str(session_id), "jti": str(uuid4()), "iss": self.issuer,
            "aud": self.access_audience, "iat": issued_at, "nbf": issued_at, "exp": expires_at,
            "token_use": "access",
        }
        if authentication_methods is not None:
            claims["amr"] = authentication_methods
        if room_name is not None:
            claims["room_name"] = room_name
        # Подписываем токен
        return jwt.encode(claims, self._private_key, algorithm="RS256")


    # Выпускаем JWT токен для возможности продолжить авторизацию через 2fa
    # Выдаём после ввода успешного пароля, данный токен действует только на проверку totp кода
    def issue_totp_challenge(
        self, *, user_id: UUID, issued_at: datetime, expires_at: datetime,
        credential_version: str, last_used_step: int | None,
    ) -> str:
        # Задаём данные для токена: id пользователя, роль и служебную информацию jwt токена
        claims = {
            "sub": str(user_id), "iss": self.issuer, "aud": self.totp_audience,
            "iat": issued_at, "nbf": issued_at, "exp": expires_at, "jti": str(uuid4()),
            "token_use": "totp_login", "credential_version": credential_version,
            "last_used_step": last_used_step,
        }
        # Подписываем токен
        return jwt.encode(claims, self._private_key, algorithm="RS256", headers={"typ": "totp+jwt"})


    # Проверияем информацию JWT токена общего назначения и декодируем его содержимое
    def decode_access_token(self, token: str) -> AccessTokenClaims:
        try:
            claims = self._decode_claims(
                token, audience=self.access_audience, token_use="access", token_type="JWT",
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


    # Проверияем информацию JWT токена TOTP аутентификации и декодируем его содержимое
    def decode_totp_challenge(self, token: str) -> TotpChallengeClaims:
        try:
            claims = self._decode_claims(
                token, audience=self.totp_audience, token_use="totp_login", token_type="totp+jwt",
                required=["credential_version"],
            )
            version = claims["credential_version"]
            if (not isinstance(version, str) or len(version) != 64
                    or any(character not in "0123456789abcdef" for character in version)):
                raise ValueError("Invalid credential version")
            if "last_used_step" not in claims:
                raise ValueError("Missing last used step")
            step = claims["last_used_step"]
            if step is not None and (type(step) is not int or step < 0):
                raise ValueError("Invalid last used step")
            return TotpChallengeClaims(
                user_id=UUID(claims["sub"]), expires_at=datetime.fromtimestamp(claims["exp"], timezone.utc),
                credential_version=version, last_used_step=step,
            )
        except (jwt.InvalidTokenError, ValueError, TypeError, KeyError, AttributeError, OverflowError, OSError) as error:
            raise InvalidTotpChallengeError("Invalid TOTP login challenge") from error

    # Общие проверки токенов
    def _decode_claims(
        self, token: str, *, audience: str, token_use: str, token_type: str, required: list[str],
    ) -> dict:
        claims = jwt.decode(
            token, self.public_key_pem, algorithms=["RS256"], audience=audience, issuer=self.issuer,
            options={
                "require": ["sub", "iss", "aud", "iat", "nbf", "exp", "jti", "token_use", *required],
                "strict_aud": True,
            },
        )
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


# Создаём объект класса 1 раз, чтобы не перечитывать сложные параметры при каждом вызове конструктора
# Намеренно не далаем класс-синглтон, для более удобной интеграции с тестами
@lru_cache(maxsize=1)
def get_token_issuer() -> JwtTokenIssuer:
    return JwtTokenIssuer(TokenSettings())
