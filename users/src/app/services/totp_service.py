from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories import RefreshSessionRepository, UserRepository
from app.schemas.totp_schemas import BeginTotpSetupRequest, ConfirmTotpSetupRequest, DisableTotpRequest
from app.security.security import verify_password
from app.security.totp import TotpSecurity, get_totp_security
from app.exceptions.service_exceptions import InvalidCredentialsError
from app.exceptions.security_exceptions import TotpSetupError


@dataclass(frozen=True)
class TotpSetup:
    provisioning_uri: str = field(repr=False)
    secret: str = field(repr=False)


@dataclass(frozen=True)
class TotpConfirmation:
    two_factor_enabled: bool
    confirmed_at: datetime


class TotpService:
    def __init__(self, session: AsyncSession, *, security: TotpSecurity | None = None) -> None:
        self.session = session
        self.users = UserRepository(session)
        self.refresh_sessions = RefreshSessionRepository(session)
        self.security = security if security is not None else get_totp_security()

    # Проверяем данные пользователя и устанавливаем ему секрет для 2fa
    # не включаем 2fa, а только генерируем секрет
    async def begin_setup(self, *, user_id: UUID, password: str) -> TotpSetup:
        # Валидация параметров через pydantic
        data = BeginTotpSetupRequest(user_id=user_id, password=password)
        user_id = data.user_id
        password = data.password.get_secret_value()

        try:
            user = await self.users.get_by_id(user_id, for_update=True)

            # Проверяем пароль
            valid = await verify_password(password, user.password_hash if user else None)
            if not valid or user is None or not user.is_active:
                raise InvalidCredentialsError("Invalid credentials")

            if user.two_factor_enabled:
                raise TotpSetupError("Disable the existing authenticator before configuring a new one")

            # Создаём секрет пользователя для 2fa
            secret, encrypted, uri = self.security.create_secret(user.id, user.email)
            await self.users.set_totp_pending(user, encrypted)
            await self.session.commit()

            # Возращаем строку настройки для сохранения пользователского ключа в его приложении-аутентификатор
            return TotpSetup(provisioning_uri=uri, secret=secret)
        except Exception:
            await self.session.rollback()
            raise

    # Пользователь подтверждает, что сохранил 2fa ключ, через ввод кода
    # если код верный => включаем 2fa
    async def confirm_setup(self, *, user_id: UUID, code: str) -> TotpConfirmation:
        # Валидация параметров через pydantic
        data = ConfirmTotpSetupRequest(user_id=user_id, code=code)
        user_id = data.user_id
        code = data.code

        try:
            user = await self.users.get_by_id(user_id, for_update=True)
            if user is None or not user.is_active:
                raise InvalidCredentialsError("Invalid credentials")

            # Пользователь не запрашивал включение 2fa
            if user.two_factor_enabled or user.totp_confirmed_at is not None or not user.totp_secret_encrypted:
                raise TotpSetupError("No pending TOTP setup")

            # Проверяем код пользователя, если не вызвалась ошибка => код верный
            now = datetime.now(timezone.utc)
            step = self.security.verify_code(
                user_id=user.id, encrypted_secret=user.totp_secret_encrypted,
                code=code, now=now, last_used_step=user.totp_last_used_step, pending=True,
            )

            # Включаем 2fa для пользователя + выходим со всех активных сессий
            await self.users.confirm_totp(user, confirmed_at=now, step=step)
            await self.refresh_sessions.revoke_all_for_user(user.id, now)
            await self.session.commit()
            return TotpConfirmation(two_factor_enabled=True, confirmed_at=now)
        except Exception:
            await self.session.rollback()
            raise

    # Отключаем 2fa
    async def disable(self, *, user_id: UUID, password: str, code: str) -> None:
        # Валидация параметров через pydantic
        data = DisableTotpRequest(user_id=user_id, password=password, code=code)
        user_id = data.user_id
        password = data.password.get_secret_value()
        code = data.code

        try:
            user = await self.users.get_by_id(user_id, for_update=True)

            # Проверяем пароль
            valid = await verify_password(password, user.password_hash if user else None)
            if not valid or user is None or not user.is_active:
                raise InvalidCredentialsError("Invalid credentials")

            if not user.two_factor_enabled or user.totp_confirmed_at is None or not user.totp_secret_encrypted:
                raise TotpSetupError("TOTP is not enabled")

            # Проверяем код 2fa
            now = datetime.now(timezone.utc)
            self.security.verify_code(
                user_id=user.id, encrypted_secret=user.totp_secret_encrypted,
                code=code, now=now, last_used_step=user.totp_last_used_step,
            )

            # Отключаем 2fa для пользователя + выходим со всех активных сессий
            await self.users.clear_totp(user)
            await self.refresh_sessions.revoke_all_for_user(user.id, now)
            await self.session.commit()
        except Exception:
            await self.session.rollback()
            raise
