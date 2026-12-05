from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class TotpSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[3] / ".env",
        env_file_encoding="utf-8", extra="ignore",
    )

    totp_encryption_key: SecretStr | None = None
    totp_issuer: str = Field(default="LiveKortex", min_length=1)
    totp_setup_lifetime_seconds: int = Field(default=600, gt=0)
