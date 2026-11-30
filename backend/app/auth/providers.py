"""소셜 로그인 제공자 (FR-AUTH-01).

OAuth 2.0 인가 코드 방식. 이메일은 받지 않고, 사용자는 제공자가 주는 고유 번호로 구분한다.
키가 없는 local·ci 환경에서는 FakeProvider가 같은 흐름을 흉내 낸다(실제 제공자 화면 없이 바로 돌아옴).
"""
from dataclasses import dataclass
from urllib.parse import urlencode

import httpx

from ..config import Settings

DEFAULT_NICKNAME = "옷장 주인"


@dataclass(frozen=True)
class ProviderUser:
    provider_user_id: str
    nickname: str


class ProviderError(Exception):
    """제공자 응답 오류 (토큰 교환 실패, 사용자 정보 없음 등)."""


def clean_nickname(raw: str | None) -> str:
    name = " ".join((raw or "").split())[:20]
    return name or DEFAULT_NICKNAME


class OAuthProvider:
    name: str

    def authorize_url(self, state: str, redirect_uri: str) -> str:
        raise NotImplementedError

    def fetch_user(self, code: str, redirect_uri: str) -> ProviderUser:
        raise NotImplementedError


class KakaoProvider(OAuthProvider):
    name = "kakao"
    AUTHORIZE = "https://kauth.kakao.com/oauth/authorize"
    TOKEN = "https://kauth.kakao.com/oauth/token"
    USER = "https://kapi.kakao.com/v2/user/me"

    def __init__(self, client_id: str, client_secret: str | None, http: httpx.Client | None = None):
        self.client_id, self.client_secret = client_id, client_secret
        self.http = http or httpx.Client(timeout=10)

    def authorize_url(self, state: str, redirect_uri: str) -> str:
        q = {"client_id": self.client_id, "redirect_uri": redirect_uri, "response_type": "code", "state": state}
        return f"{self.AUTHORIZE}?{urlencode(q)}"

    def fetch_user(self, code: str, redirect_uri: str) -> ProviderUser:
        data = {"grant_type": "authorization_code", "client_id": self.client_id, "redirect_uri": redirect_uri,
                "code": code}
        if self.client_secret:
            data["client_secret"] = self.client_secret
        try:
            tok = self.http.post(self.TOKEN, data=data)
            tok.raise_for_status()
            access = tok.json()["access_token"]
            me = self.http.get(self.USER, headers={"Authorization": f"Bearer {access}"})
            me.raise_for_status()
            body = me.json()
        except (httpx.HTTPError, KeyError, ValueError) as e:
            raise ProviderError(f"kakao: {e.__class__.__name__}") from e
        if "id" not in body:
            raise ProviderError("kakao: id 없음")
        profile = (body.get("kakao_account") or {}).get("profile") or {}
        nickname = profile.get("nickname") or (body.get("properties") or {}).get("nickname")
        return ProviderUser(str(body["id"]), clean_nickname(nickname))


class GoogleProvider(OAuthProvider):
    name = "google"
    AUTHORIZE = "https://accounts.google.com/o/oauth2/v2/auth"
    TOKEN = "https://oauth2.googleapis.com/token"
    USER = "https://openidconnect.googleapis.com/v1/userinfo"

    def __init__(self, client_id: str, client_secret: str | None, http: httpx.Client | None = None):
        self.client_id, self.client_secret = client_id, client_secret
        self.http = http or httpx.Client(timeout=10)

    def authorize_url(self, state: str, redirect_uri: str) -> str:
        q = {"client_id": self.client_id, "redirect_uri": redirect_uri, "response_type": "code",
             "scope": "openid profile", "state": state, "prompt": "select_account"}
        return f"{self.AUTHORIZE}?{urlencode(q)}"

    def fetch_user(self, code: str, redirect_uri: str) -> ProviderUser:
        data = {"grant_type": "authorization_code", "client_id": self.client_id,
                "client_secret": self.client_secret or "", "redirect_uri": redirect_uri, "code": code}
        try:
            tok = self.http.post(self.TOKEN, data=data)
            tok.raise_for_status()
            access = tok.json()["access_token"]
            me = self.http.get(self.USER, headers={"Authorization": f"Bearer {access}"})
            me.raise_for_status()
            body = me.json()
        except (httpx.HTTPError, KeyError, ValueError) as e:
            raise ProviderError(f"google: {e.__class__.__name__}") from e
        if not body.get("sub"):
            raise ProviderError("google: sub 없음")
        return ProviderUser(str(body["sub"]), clean_nickname(body.get("name") or body.get("given_name")))


class FakeProvider(OAuthProvider):
    """개발용 가짜 제공자. /api/auth/dev/{provider}/authorize가 바로 콜백으로 돌려보낸다 (local·ci 전용)."""

    def __init__(self, name: str):
        self.name = name

    def authorize_url(self, state: str, redirect_uri: str) -> str:
        return f"/api/auth/dev/{self.name}/authorize?{urlencode({'state': state})}"

    def fetch_user(self, code: str, redirect_uri: str) -> ProviderUser:
        if not code.startswith(f"dev-{self.name}-"):
            raise ProviderError("dev: 알 수 없는 코드")
        n = code.rsplit("-", 1)[1]
        label = "카카오" if self.name == "kakao" else "구글"
        return ProviderUser(f"dev-{self.name}-{n}", f"테스트 {label} {n}")


def get_provider(name: str, settings: Settings) -> OAuthProvider | None:
    """설정에 맞는 제공자. 키가 없고 개발 환경이 아니면 None (로그인 불가)."""
    if name == "kakao" and settings.kakao_client_id:
        secret = settings.kakao_client_secret.get_secret_value() if settings.kakao_client_secret else None
        return KakaoProvider(settings.kakao_client_id, secret)
    if name == "google" and settings.google_client_id:
        secret = settings.google_client_secret.get_secret_value() if settings.google_client_secret else None
        return GoogleProvider(settings.google_client_id, secret)
    if settings.is_dev and name in ("kakao", "google"):
        return FakeProvider(name)
    return None
