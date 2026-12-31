from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


# Настройки создания конференций
class ConferenceSettings(BaseSettings):

    # Задаём расположение .env файла
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[3] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    conference_create_max_attempts: int = Field(default=10, gt=0)
    conference_deactivation_interval_seconds: int = Field(default=60, gt=0)
