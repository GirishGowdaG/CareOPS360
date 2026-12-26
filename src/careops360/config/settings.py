from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", hide_input_in_errors=True, frozen=True
    )
    app_name: str = Field(default="careops360", pattern=r"^[a-z][a-z0-9_-]{0,39}$")
    app_env: Literal["development", "test", "local"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    default_hospital_id: str = Field(default="H01", pattern=r"^H(0[1-9]|10)$")
    reporting_timezone: str = "Asia/Kolkata"
    synthetic_data_only: bool = True

    @field_validator("synthetic_data_only")
    @classmethod
    def require_synthetic(cls, value: bool) -> bool:
        if not value:
            raise ValueError("Only synthetic data is allowed")
        return value

    @field_validator("reporting_timezone")
    @classmethod
    def timezone_exists(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except (ZoneInfoNotFoundError, ValueError, OSError) as exc:
            raise ValueError("Unknown reporting timezone") from exc
        return value
