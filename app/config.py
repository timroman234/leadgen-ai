from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Application
    app_env: str = "development"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    app_log_level: str = "INFO"

    # Database
    database_url: str = "sqlite+aiosqlite:///./speed_to_lead.db"

    # OpenAI
    openai_api_key: str = ""
    openai_model: str = "gpt-4.1-mini"
    openai_max_tokens: int = 500
    openai_temperature: float = 0.3

    # Email — Default Provider (Resend)
    resend_api_key: str = ""
    default_from_email: str = "leads@yourdomain.com"
    default_from_name: str = "Your Company"

    # Streamlit Dashboard
    dashboard_api_url: str = "http://localhost:8000"
    dashboard_secret_key: str = "change-me"

    # Encryption
    encryption_key: str = ""  # Fernet key for email_config encryption

    # Optional
    sentry_dsn: str = ""
    redis_url: str = ""

    @property
    def is_development(self) -> bool:
        return self.app_env == "development"

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
