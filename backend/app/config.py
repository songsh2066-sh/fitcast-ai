"""환경 변수 설정.

값은 backend/.env 또는 실행 환경의 환경 변수에서 읽는다. 비밀 값(API 키, 로그인 키)은 저장소에 넣지 않는다.
"""
from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "local"  # local | ci | production
    database_url: str = "postgresql://fitcast:fitcast@localhost:5432/fitcast"
    # 사용자가 접속하는 프론트엔드 주소. 로그인 돌아올 주소와 Origin 검사에 쓴다.
    public_base_url: str = "http://localhost:3000"

    # 세션 쿠키 (API 명세서 v1.1 2장: fc_session, HttpOnly, Secure, SameSite=Lax, 30일)
    session_days: int = 30
    session_cookie_secure: bool | None = None  # 비우면 local·ci에서는 False, 그 밖에는 True

    # 소셜 로그인 키 (5일차). 비어 있으면 local·ci에서는 개발용 가짜 로그인을 쓴다.
    kakao_client_id: str = ""  # 카카오 REST API 키
    kakao_client_secret: SecretStr | None = None
    google_client_id: str = ""
    google_client_secret: SecretStr | None = None

    # AI (서버 환경 변수에만 둔다. 7일차부터 사용)
    anthropic_api_key: SecretStr | None = None
    chat_model: str = "claude-opus-5-5"
    tagging_model: str = "claude-haiku-5-5"
    tagging_review_model: str = "claude-sonnet-5-5"
    monthly_budget_usd: float = 30.0

    @property
    def is_dev(self) -> bool:
        return self.app_env in ("local", "ci")

    @property
    def cookie_secure(self) -> bool:
        return (not self.is_dev) if self.session_cookie_secure is None else self.session_cookie_secure


@lru_cache
def get_settings() -> Settings:
    return Settings()
