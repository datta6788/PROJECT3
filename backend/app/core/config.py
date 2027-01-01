"""Runtime configuration. Credentials come from local environment configuration."""
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class AppConfig(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="WYJ_", extra="ignore")

    jooble_api_key: SecretStr | None = None
    timezone: str = "Asia/Kolkata"
    storage: Literal["memory", "postgresql"] = "memory"
    db_host: str = "db"
    db_port: int = Field(default=5432, ge=1, le=65535)
    db_name: str = "wyj"
    db_user: str = "wyj"
    db_password: SecretStr | None = None
    allowed_origins: list[str] = Field(default_factory=lambda: [
        "http://127.0.0.1:5173", "http://localhost:5173"
    ])
    allowed_hosts: list[str] = Field(default_factory=lambda: [
        "127.0.0.1", "localhost", "backend"
    ])

    @field_validator("timezone")
    @classmethod
    def valid_timezone(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except ZoneInfoNotFoundError as exc:
            raise ValueError("Use a valid IANA timezone, e.g. Asia/Kolkata") from exc
        return value
