"""Application configuration loaded from environment variables."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    nova_env: str = "development"
    nova_service_name: str = "nova-core"
    nova_api_prefix: str = "/api/v1"
    nova_allowed_origins: str = "http://localhost:3000"

    database_url: str = "postgresql+asyncpg://nova:nova@localhost:5432/nova"

    auth_jwks_url: str = ""
    auth_issuer: str = ""
    auth_audience: str = ""

    ai_base_url: str = "https://api.openai.com/v1"
    ai_api_key: str = ""
    ai_model: str = ""
    ai_timeout_seconds: float = 45.0


settings = Settings()
