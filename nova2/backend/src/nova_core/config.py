"""Application configuration loaded from environment variables."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    nova_env: str = "development"
    nova_service_name: str = "nova-core"
    nova_api_prefix: str = "/api/v1"
    nova_allowed_origins: str = "http://localhost:3000"


settings = Settings()
