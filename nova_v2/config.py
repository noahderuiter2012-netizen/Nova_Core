from dataclasses import dataclass
import os


def _bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    app_name: str = "NOVA 2.0"
    access_key: str = os.getenv("NOVA_ACCESS_KEY", "")
    developer_key: str = os.getenv("NOVA_DEVELOPER_KEY", "")
    ai_api_key: str = os.getenv("NOVA_AI_API_KEY") or os.getenv("GROQ_API_KEY", "")
    ai_base_url: str = os.getenv("NOVA_AI_BASE_URL", "https://api.groq.com/openai/v1")
    ai_model: str = os.getenv("NOVA_AI_MODEL", "openai/gpt-oss-20b")
    vision_model: str = os.getenv("NOVA_VISION_MODEL", "Qwen/Qwen3-VL-30B-A3B-Instruct")
    database_path: str = os.getenv("NOVA_DATABASE_PATH", "data/nova.sqlite3")
    cookie_secure: bool = _bool("NOVA_COOKIE_SECURE", True)
    max_history_messages: int = int(os.getenv("NOVA_MAX_HISTORY_MESSAGES", "24"))
    max_output_tokens: int = int(os.getenv("NOVA_MAX_OUTPUT_TOKENS", "1400"))
    request_timeout_seconds: float = float(os.getenv("NOVA_REQUEST_TIMEOUT", "45"))
    max_image_bytes: int = 8 * 1024 * 1024


settings = Settings()
