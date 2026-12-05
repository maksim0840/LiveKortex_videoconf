from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from hmac import compare_digest
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.config.token_config import TokenSettings
from app.models import Guest, RefreshSession, User
from app.repositories import GuestRepository, RefreshSessionRepository, UserRepository
from app.schemas.auth_schemas import GuestSessionCreateRequest, LogoutRequest, RefreshTokensRequest, UserLoginRequest
from app.schemas.totp_schemas import VerifyTotpLoginRequest
from app.security.security import verify_password
from app.security.totp import TotpSecurity, credential_version, get_totp_security
from app.security.jwt_tokens import JwtTokenIssuer, generate_refresh_token, get_token_issuer, hash_refresh_token
from app.exceptions.service_exceptions import InvalidCredentialsError, InvalidRefreshTokenError, SecondFactorRequiredError
from app.exceptions.security_exceptions import InvalidTotpChallengeError


@dataclass(frozen=True)
class TokenPair:
    access_token: str = field(repr=False)
    refresh_token: str = field(repr=False)
    access_token_expires_at: datetime
    refresh_token_expires_at: datetime
    session_expires_at: datetime
    session_id: UUID
    token_type: str = "Bearer"


@dataclass(frozen=True)
class TotpLoginChallenge:
    challenge_token: str = field(repr=False)
    expires_at: datetime


class AuthService:
    def __init__(self, session: AsyncSession, *, settings: TokenSettings | None = None, token_issuer: JwtTokenIssuer | None = None, totp_security: TotpSecurity | None = None) -> None:
        self.totp_security = totp_security if totp_security is not None else get_totp_security()
        self.session = session
        token_settings = settings if settings is not None else TokenSettings()
        self.jwt_access_token_lifetime_seconds = token_settings.jwt_access_token_lifetime_seconds
        self.jwt_totp_token_lifetime_seconds = token_settings.jwt_totp_token_lifetime_seconds
        self.user_refresh_token_lifetime_seconds = token_settings.user_refresh_token_lifetime_seconds
        self.user_session_max_lifetime_seconds = token_settings.user_session_max_lifetime_seconds
        self.guest_refresh_token_lifetime_seconds = token_settings.guest_refresh_token_lifetime_seconds
        self.guest_session_max_lifetime_seconds = token_settings.guest_session_max_lifetime_seconds
        if token_issuer is not None:
            self.token_issuer = token_issuer
        elif settings is not None:
            self.token_issuer = JwtTokenIssuer(token_settings)
        else:
            self.token_issuer = get_token_issuer()
        self.repository = RefreshSessionRepository(session)
        self.users = UserRepository(session)
        self.guests = GuestRepository(session)

    # Логиним пользователя
    async def login(self, *, email: str, password: str) -> TokenPair | TotpLoginChallenge:
        # Валидация параметров через pydantic
        data = UserLoginRequest(email=email, password=password)
        email = str(data.email)
        password = data.password.get_secret_value()

        try:
            user = await self.users.get_by_email(email, for_update=True)

            # Проверяем пароль
            valid = await verify_password(
                password, user.password_hash if user is not None else None,
            )
            if not valid or user is None or not user.is_active:
                raise InvalidCredentialsError("Invalid credentials")

            now = datetime.now(timezone.utc)

            # Если включена 2fa - запрашиваем код
            if user.two_factor_enabled:
                if not user.totp_secret_encrypted or user.totp_confirmed_at is None:
                    raise SecondFactorRequiredError("Second-factor configuration is incomplete")
                expires = now + timedelta(seconds=self.jwt_totp_token_lifetime_seconds)
                challenge = self.token_issuer.issue_totp_challenge(
                    user_id=user.id, issued_at=now, expires_at=expires,
                    credential_version=credential_version(user.password_hash, user.totp_secret_encrypted, user.totp_confirmed_at),
                    last_used_step=user.totp_last_used_step,
                )
                await self.session.commit()
                return TotpLoginChallenge(challenge_token=challenge, expires_at=expires)

            # Подтверждаем вход через создание новой сессии и возращаем пару ключей jwt + refresh
            user.last_login_at = now
            pair = await self._create_session(user, now)
            await self.session.commit()
            return pair
        except Exception:
            await self.session.rollback()
            raise

    # Логиними пользователя после подтверждения 2fa
    async def verify_totp_login(self, *, challenge_token: str, code: str) -> TokenPair:
        # Валидация параметров через pydantic
        data = VerifyTotpLoginRequest(challenge_token=challenge_token, code=code)
        challenge_token = data.challenge_token.get_secret_value()
        code = data.code

        try:
            # Получаем информацию о метаданных токена
            claims = self.token_issuer.decode_totp_challenge(challenge_token)

            user = await self.users.get_by_id(claims.user_id, for_update=True)
            if (user is None or not user.is_active or not user.two_factor_enabled
                    or user.totp_confirmed_at is None or not user.totp_secret_encrypted):
                raise InvalidTotpChallengeError("Invalid TOTP login challenge")

            # Создаём отпечаток текущих настроек входа пользователей
            version = credential_version(user.password_hash, user.totp_secret_encrypted, user.totp_confirmed_at)
            if not compare_digest(version, claims.credential_version) or user.totp_last_used_step != claims.last_used_step:
                raise InvalidTotpChallengeError("TOTP login challenge is no longer valid")

            now = datetime.now(timezone.utc)
            if now >= claims.expires_at:
                raise InvalidTotpChallengeError("TOTP login challenge has expired")

            step = self.totp_security.verify_code(
                user_id=user.id, encrypted_secret=user.totp_secret_encrypted, code=code,
                now=now, last_used_step=user.totp_last_used_step,
            )
            await self.users.record_totp_step(user, step)
            user.last_login_at = now
            pair = await self._create_session(user, now)
            await self.session.commit()
            return pair
        except Exception:
            await self.session.rollback()
            raise

    async def create_guest_session(self, *, guest_id: UUID) -> TokenPair:
        # Валидация параметров через pydantic
        data = GuestSessionCreateRequest(guest_id=guest_id)
        guest_id = data.guest_id

        try:
            owner = await self.guests.get_by_id(guest_id)
            now = datetime.now(timezone.utc)
            if owner is None or owner.revoked_at is not None or owner.expires_at <= now:
                raise InvalidCredentialsError("Invalid guest")
            pair = await self._create_session(owner, now)
            await self.session.commit()
            return pair
        except Exception:
            await self.session.rollback()
            raise

    async def refresh_tokens(self, *, refresh_token: str) -> TokenPair:
        # Валидация параметров через pydantic
        data = RefreshTokensRequest(refresh_token=refresh_token)
        refresh_token = data.refresh_token.get_secret_value()

        token_hash = hash_refresh_token(refresh_token)
        try:
            preview = await self.repository.get_by_token_hash(token_hash)
            if preview is None:
                raise InvalidRefreshTokenError("Invalid refresh token")
            owner = None
            if preview.user_id is not None:
                owner = await self.users.get_by_id(preview.user_id, for_update=True)
            current = await self.repository.get_by_token_hash(token_hash, for_update=True)
            now = datetime.now(timezone.utc)
            if (current is None or current.revoked_at is not None
                    or current.expires_at <= now or current.refresh_token_expires_at <= now):
                raise InvalidRefreshTokenError("Invalid refresh token")
            if current.user_id is not None:
                if owner is None or not owner.is_active:
                    raise InvalidRefreshTokenError("Invalid refresh token")
                if owner.two_factor_enabled:
                    if not owner.totp_secret_encrypted or owner.totp_confirmed_at is None:
                        raise SecondFactorRequiredError("Second-factor configuration is incomplete")
                    if current.created_at < owner.totp_confirmed_at:
                        raise InvalidRefreshTokenError("Session predates second-factor verification")
            else:
                owner = await self.guests.get_by_id(current.guest_id)
                if owner is None or owner.revoked_at is not None or owner.expires_at <= now:
                    raise InvalidRefreshTokenError("Invalid refresh token")
            secret = generate_refresh_token()
            current.refresh_token_hash = hash_refresh_token(secret)
            current.last_refreshed_at = now
            current.refresh_token_expires_at = self._refresh_expiry(owner, now, current.expires_at)
            pair = self._token_pair(current, owner, secret, now)
            await self.session.commit()
            return pair
        except Exception:
            await self.session.rollback()
            raise

    async def logout(self, *, refresh_token: str) -> None:
        # Валидация параметров через pydantic
        data = LogoutRequest(refresh_token=refresh_token)
        refresh_token = data.refresh_token.get_secret_value()

        try:
            preview = await self.repository.get_by_token_hash(
                hash_refresh_token(refresh_token),
            )
            if preview is not None:
                current = await self.repository.get_by_id(preview.id, for_update=True)
                if current is not None and current.revoked_at is None:
                    current.revoked_at = datetime.now(timezone.utc)
            await self.session.commit()
        except Exception:
            await self.session.rollback()
            raise

    # Создаём новую сессию и пару ключе jwt + refresh
    async def _create_session(self, owner: User | Guest, now: datetime) -> TokenPair:
        if isinstance(owner, User):
            expires = now + timedelta(seconds=self.user_session_max_lifetime_seconds)
        else:
            expires = min(owner.expires_at, now + timedelta(seconds=self.guest_session_max_lifetime_seconds))
        secret = generate_refresh_token()
        current = RefreshSession(
            user_id=owner.id if isinstance(owner, User) else None,
            guest_id=owner.id if isinstance(owner, Guest) else None,
            refresh_token_hash=hash_refresh_token(secret), created_at=now,
            last_refreshed_at=now, expires_at=expires,
            refresh_token_expires_at=self._refresh_expiry(owner, now, expires),
        )
        await self.repository.add(current)
        return self._token_pair(current, owner, secret, now)

    # Вычисляем дату окончания refresh-токена
    def _refresh_expiry(self, owner: User | Guest, now: datetime, expires: datetime) -> datetime:
        if isinstance(owner, User):
            lifetime = self.user_refresh_token_lifetime_seconds
        else:
            lifetime = self.guest_refresh_token_lifetime_seconds
            expires = min(expires, owner.expires_at)
        return min(now + timedelta(seconds=lifetime), expires)

    # Создаём пару ключе jwt + refresh
    def _token_pair(
        self, current: RefreshSession, owner: User | Guest, secret: str, now: datetime,
    ) -> TokenPair:
        expires = min(now + timedelta(seconds=self.jwt_access_token_lifetime_seconds), current.expires_at)
        if isinstance(owner, Guest):
            expires = min(expires, owner.expires_at)
        if int(expires.timestamp()) <= int(now.timestamp()):
            raise InvalidRefreshTokenError("Session expires too soon to issue a token")
        access = self.token_issuer.issue_access_token(
            subject_id=owner.id, subject_type="user" if isinstance(owner, User) else "guest",
            role=owner.role.value if isinstance(owner, User) else "guest",
            session_id=current.id, issued_at=now, expires_at=expires,
            room_name=owner.room_name if isinstance(owner, Guest) else None,
            authentication_methods=(
                ["pwd", "otp"] if owner.two_factor_enabled else ["pwd"]
            ) if isinstance(owner, User) else ["guest"],
        )
        return TokenPair(
            access_token=access, refresh_token=secret, access_token_expires_at=expires,
            refresh_token_expires_at=current.refresh_token_expires_at,
            session_expires_at=current.expires_at, session_id=current.id,
        )
