from datetime import datetime
from functools import lru_cache
from hashlib import sha256
from hmac import compare_digest
import json
from uuid import UUID

from cryptography.fernet import Fernet, InvalidToken
import pyotp

from app.config.totp_config import TotpSettings
from app.exceptions.security_exceptions import InvalidTotpCodeError, TotpConfigurationError, TotpSetupError


# Отпечаток текущих настроек входа пользователей
# нужен, чтобы подтвердить 2fa код только в том случае, если остальные настройки входа пользователя не поменялись за время написания кода (пароль тот же)
def credential_version(password_hash: str, encrypted_secret: str, confirmed_at: datetime) -> str:
    return sha256(json.dumps([password_hash, encrypted_secret, confirmed_at.isoformat()]).encode()).hexdigest()


# Проверка 2fa кодов аутентификации
class TotpSecurity:
    def __init__(self, settings: TotpSettings) -> None:
        if settings.totp_encryption_key is None:
            raise TotpConfigurationError("TOTP encryption key is not configured")
        try:
            # Создаём объект шифрования пользовательских TOTP-секретов
            self._fernet = Fernet(settings.totp_encryption_key.get_secret_value().encode())
        except (ValueError, TypeError) as error:
            raise TotpConfigurationError("Invalid TOTP encryption key") from error
        self.issuer = settings.totp_issuer
        self.setup_lifetime_seconds = settings.totp_setup_lifetime_seconds

    def create_secret(self, user_id: UUID, email: str) -> tuple[str, str, str]:
        # Создаём секрет пользователя
        secret = pyotp.random_base32()
        # Шифруем секрет пользователя (+встраиваем дополнительную проверку принадлежности по user_id) для безопасного хранения в базе
        payload = json.dumps({"user_id": str(user_id), "secret": secret}).encode()
        encrypted = self._fernet.encrypt(payload).decode()
        # Создаём строку настройки для сохранения пользователского ключа в его приложении-аутентификатор
        uri = pyotp.TOTP(secret).provisioning_uri(name=email, issuer_name=self.issuer)
        return secret, encrypted, uri

    # Проверяем 2fa код пользователя
    def verify_code(
        self, *, user_id: UUID, encrypted_secret: str, code: str, now: datetime,
        last_used_step: int | None, pending: bool = False,
    ) -> int:
        try:
            # Расшифровываем секрет пользователя, полученный из базы данных
            # дополнительно проверяем актуальность этого ключа по времени (если она задана)
            payload = self._fernet.decrypt(encrypted_secret.encode(), ttl=self.setup_lifetime_seconds if pending else None)
            # Расшифровываем метаифномрацию: id пользователя и сам секрет
            data = json.loads(payload)
            if data.get("user_id") != str(user_id) or not isinstance(data.get("secret"), str):
                raise ValueError("Invalid TOTP credential")
            totp = pyotp.TOTP(data["secret"])

            # Получаем порядковый номер текущего 30-ти секундного интервала
            current_step = int(now.timestamp()) // totp.interval

            # Проверяем соотвесвует ли пользовательский код, реальному (с учётом расхождения времени +- 1 окно в 30 сек)
            for step in (current_step - 1, current_step, current_step + 1):
                # Сравниваем реальный пользователя код с ожидаемым
                if compare_digest(totp.at(step * totp.interval), code):
                    # Если этот же код уже был использован в нашем сервисе раньше - отклоняем
                    if last_used_step is not None and step <= last_used_step:
                        raise InvalidTotpCodeError("Invalid or already used TOTP code")
                    # Возращаем номер 30-секундного интервала, за который был подтверждён код
                    return step
        except InvalidToken as error:
            if pending:
                raise TotpSetupError("TOTP setup is expired or invalid") from error
            raise TotpConfigurationError("Cannot decrypt TOTP credential") from error
        except (ValueError, TypeError, KeyError, AttributeError) as error:
            raise TotpConfigurationError("Invalid TOTP credential") from error
        raise InvalidTotpCodeError("Invalid or already used TOTP code")


# Создаём объект класса 1 раз, чтобы не перечитывать сложные параметры при каждом вызове конструктора
# Намеренно не далаем класс-синглтон, для более удобной интеграции с тестами
@lru_cache(maxsize=1)
def get_totp_security() -> TotpSecurity:
    return TotpSecurity(TotpSettings())
