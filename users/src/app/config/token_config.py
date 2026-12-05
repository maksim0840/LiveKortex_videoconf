from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class TokenSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[3] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    jwt_access_token_lifetime_seconds: int = Field(default=1800, gt=0)
    # JWT второго этапа входа: 5 минут, без refresh-токена и продления.
    jwt_totp_token_lifetime_seconds: int = Field(default=300, gt=0)

    user_refresh_token_lifetime_seconds: int = Field(default=604800, gt=0)
    user_session_max_lifetime_seconds: int = Field(default=2592000, gt=0)

    guest_refresh_token_lifetime_seconds: int = Field(default=18000, gt=0)
    guest_session_max_lifetime_seconds: int = Field(default=18000, gt=0)

    jwt_private_key: SecretStr | None = None
    jwt_issuer: str = Field(default="livekortex-users", min_length=1)
    # Получатель JWT доступа к API приложения; права проверяются отдельно.
    jwt_access_audience: str = Field(default="livekortex-api", min_length=1)
    # Получатель временного JWT только для завершения входа с TOTP.
    jwt_totp_audience: str = Field(default="livekortex-api:totp-login", min_length=1)
