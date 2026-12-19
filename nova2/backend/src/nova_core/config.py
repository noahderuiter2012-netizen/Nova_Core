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

    # No pretend local database: persistence is unavailable until configured.
    database_url: str = ""

    auth_jwks_url: str = ""
    auth_issuer: str = ""
    auth_audience: str = ""

    # Local-only is the safe default: no hosted model calls unless explicitly enabled.
    ai_local_only: bool = True
    ai_provider: str = "ollama"
    ai_base_url: str = "http://127.0.0.1:11434/v1"
    ai_api_key: str = ""
    ai_account_id: str = ""
    ai_model: str = ""
    ai_timeout_seconds: float = 120.0


settings = Settings()
