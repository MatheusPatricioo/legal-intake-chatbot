from pydantic import SecretStr
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Read from the environment variables; see .env.example."""

    webhook_token: SecretStr
    model_name: str = "ollama_chat/qwen2.5:7b"
    database_url: str = "sqlite+aiosqlite:///./intake.sqlite3"
    partner_webhook_url: str = ""
    partner_webhook_token: SecretStr = SecretStr("")
