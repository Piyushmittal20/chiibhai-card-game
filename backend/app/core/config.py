"""Environment-driven application configuration for chii-bhai-backend."""

from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "chii-bhai-backend"
    app_env: str = "development"
    debug: bool = True
    host: str = "0.0.0.0"
    port: int = 8000

    api_v1_prefix: str = "/api/v1"
    database_url: str = "sqlite:///./chiibhai.db"

    # Security - override via .env in production. Never commit real secrets.
    jwt_secret_key: str = "dev-only-insecure-change-me-in-env-chii-bhai-secret-key"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 30

    # Google Sign-In OAuth 2.0 Web Client ID (configured via .env)
    google_web_client_id: str = ""

    # CORS
    cors_origins: str = "http://localhost:3000,http://10.0.2.2:8000,http://127.0.0.1:8000"

    # Multiplayer & AI bot timing
    reconnect_grace_seconds: float = 25.0
    bot_move_delay_seconds: float = 0.6
    vote_timeout_seconds: float = 45.0

    # Rate limiting
    rate_limit_enabled: bool = True
    rate_limit_auth_per_minute: int = 20
    rate_limit_general_per_minute: int = 120

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        return self.app_env.lower() == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
