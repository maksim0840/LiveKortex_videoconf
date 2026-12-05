from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class LiveKitSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[3] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    livekit_api_key: str | None = None
    livekit_api_secret: SecretStr | None = None
    livekit_url: str | None = None
    livekit_api_url: str | None = None
