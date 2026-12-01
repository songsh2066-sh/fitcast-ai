"""환경 변수 설정.

값은 backend/.env 또는 실행 환경의 환경 변수에서 읽는다. 비밀 값(API 키, 로그인 키)은 저장소에 넣지 않는다.
"""
from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "local"  # local | ci | production
    # localhost 대신 IPv4 주소: Windows에서 IPv6(::1)부터 시도하느라 늦어지지 않게 (DB는 127.0.0.1에만 열려 있다)
    database_url: str = "postgresql://fitcast:fitcast@127.0.0.1:5433/fitcast"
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

    # 사진 저장소 (6일차). local: 백엔드가 직접 파일로 저장하고 서명 URL을 발급한다.
    # 배포 때 S3 호환 저장소로 바꿀 수 있게 같은 방식을 쓴다. 서명 키가 비어 있으면 local·ci에서만 개발용 키를 쓴다.
    storage_backend: str = "local"
    storage_dir: str = "var/storage"
    storage_signing_key: SecretStr | None = None
    upload_url_minutes: int = 15   # 업로드 URL 수명 (API 명세: 15분)
    image_url_minutes: int = 60    # 사진 보기 URL 수명 (API 명세: 1시간)
    uploads_per_day: int = 100     # 사용자별 하루 사진 수 (API 명세: 사진 하루 100장)
    upload_ttl_hours: int = 24     # 저장하지 않은 업로드를 지우는 시간

    # AI (서버 환경 변수에만 둔다. 7일차부터 사용)
    anthropic_api_key: SecretStr | None = None
    # 계정(사람)에 묶인 키(sk-ant-usr-…)는 어느 워크스페이스로 쓸지 함께 보내야 한다.
    # 워크스페이스 안에서 만든 키(sk-ant-api…)는 비워 둔다.
    anthropic_workspace_id: str = ""
    anthropic_base_url: str = "https://api.anthropic.com"
    ai_timeout_seconds: float = 30.0
    chat_model: str = "claude-opus-5-5"
    tagging_model: str = "claude-haiku-5-5"
    tagging_review_model: str = "claude-sonnet-5-5"
    # 첫 분석에서 종류(대분류·세부 종류) 신뢰도가 이 값보다 낮으면 재분석 모델로 한 번 더 본다 (7일차 평가로 정함)
    tagging_review_threshold: float = 0.7
    # 생각(thinking)의 양: low | medium | high. 태깅은 짧은 분류라 low로 두어 시간과 비용을 줄인다.
    tagging_effort: str = "low"
    monthly_budget_usd: float = 30.0

    @property
    def ai_enabled(self) -> bool:
        return self.anthropic_api_key is not None and bool(self.anthropic_api_key.get_secret_value().strip())

    @property
    def is_dev(self) -> bool:
        return self.app_env in ("local", "ci")

    @property
    def signing_key(self) -> bytes:
        if self.storage_signing_key is not None:
            return self.storage_signing_key.get_secret_value().encode()
        if self.is_dev:
            return b"fitcast-dev-only-signing-key"  # 개발용. 운영에서는 STORAGE_SIGNING_KEY가 반드시 있어야 한다
        raise RuntimeError("STORAGE_SIGNING_KEY가 없습니다")

    @property
    def cookie_secure(self) -> bool:
        return (not self.is_dev) if self.session_cookie_secure is None else self.session_cookie_secure


@lru_cache
def get_settings() -> Settings:
    return Settings()
