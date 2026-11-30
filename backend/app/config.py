"""환경 변수 설정.

값은 backend/.env 또는 실행 환경의 환경 변수에서 읽는다. 비밀 값(API 키 등)은 저장소에 넣지 않는다.
"""
from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "local"
    database_url: str = "postgresql://fitcast:fitcast@localhost:5432/fitcast"

    # AI (서버 환경 변수에만 둔다. 4일차에는 쓰지 않음)
    anthropic_api_key: SecretStr | None = None
    chat_model: str = "claude-opus-5-5"
    tagging_model: str = "claude-haiku-5-5"
    tagging_review_model: str = "claude-sonnet-5-5"
    monthly_budget_usd: float = 30.0


@lru_cache
def get_settings() -> Settings:
    return Settings()
