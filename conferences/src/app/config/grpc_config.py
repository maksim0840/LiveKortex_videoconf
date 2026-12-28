from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


# Настройки gRPC-сервера конференций
class GrpcSettings(BaseSettings):

    # Задаём расположение .env файла
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[3] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    conferences_grpc_host: str = Field(default="127.0.0.1", min_length=1)
    conferences_grpc_port: int = Field(default=50052, ge=1, le=65535)
