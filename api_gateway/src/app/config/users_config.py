from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class UsersSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[3] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    users_grpc_target: str = Field(default="127.0.0.1:50051", min_length=1)
    users_grpc_timeout_seconds: float = Field(default=5.0, gt=0, allow_inf_nan=False)
