from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class TokenSettings(BaseSettings):

    # Задаём расположение .env файла
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[3] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
    )

    jwt_public_key: str = Field(min_length=1)
    jwt_issuer: str = Field(default="livekortex-users", min_length=1)
    jwt_access_audience: str = Field(default="livekortex-api", min_length=1)
