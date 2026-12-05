from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class TokenSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[3] / ".env", extra="ignore",
    )

    jwt_public_key: str = ""
    jwt_issuer: str = "livekortex-users"
    jwt_access_audience: str = "livekortex-api"

