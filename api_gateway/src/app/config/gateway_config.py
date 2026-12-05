from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class GatewaySettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[3] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    gateway_host: str = Field(default="127.0.0.1", min_length=1)
    gateway_port: int = Field(default=3000, ge=1, le=65535)
    gateway_title: str = Field(default="LiveKortex API Gateway", min_length=1)
