"""App settings from environment variables / .env (pydantic-settings)."""

from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    telegram_bot_token: SecretStr | None = None  # SecretStr: never printed in logs/reprs
    db_path: Path = Path("data/job-scout.db")
    profiles_dir: Path = Path("profiles")
