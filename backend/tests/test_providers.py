"""카카오·구글 제공자 단위 테스트. 실제 서버 대신 httpx.MockTransport로 응답을 흉내 낸다."""
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest

from app.auth.providers import (
    DEFAULT_NICKNAME,
    FakeProvider,
    GoogleProvider,
    KakaoProvider,
    ProviderError,
    clean_nickname,
    get_provider,
)
from app.config import Settings

REDIRECT = "http://localhost:3000/api/auth/kakao/callback"


def mock(handler) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_kakao_authorize_url():
    url = KakaoProvider("rest-key", "secret").authorize_url("st", REDIRECT)
    q = parse_qs(urlsplit(url).query)
    assert url.startswith("https://kauth.kakao.com/oauth/authorize?")
    assert q == {"client_id": ["rest-key"], "redirect_uri": [REDIRECT], "response_type": ["code"], "state": ["st"]}


def test_kakao_fetch_user():
    seen = {}

    def handler(req: httpx.Request):
        if req.url.path == "/oauth/token":
            seen["form"] = parse_qs(req.content.decode())
            return httpx.Response(200, json={"access_token": "at", "token_type": "bearer"})
        assert req.headers["authorization"] == "Bearer at"
        return httpx.Response(200, json={"id": 4242, "kakao_account": {"profile": {"nickname": "  추위 타는   상헌 "}}})

    u = KakaoProvider("rest-key", "secret", mock(handler)).fetch_user("the-code", REDIRECT)
    assert u.provider_user_id == "4242" and u.nickname == "추위 타는 상헌"
    assert seen["form"]["code"] == ["the-code"] and seen["form"]["client_secret"] == ["secret"]


def test_kakao_errors():
    with pytest.raises(ProviderError):
        KakaoProvider("k", None, mock(lambda r: httpx.Response(401, json={}))).fetch_user("c", REDIRECT)

    def no_id(req):
        if req.url.path == "/oauth/token":
            return httpx.Response(200, json={"access_token": "at"})
        return httpx.Response(200, json={"kakao_account": {}})

    with pytest.raises(ProviderError):
        KakaoProvider("k", None, mock(no_id)).fetch_user("c", REDIRECT)


def test_google_authorize_and_fetch():
    url = GoogleProvider("gid", "gsecret").authorize_url("st", REDIRECT)
    q = parse_qs(urlsplit(url).query)
    assert q["scope"] == ["openid profile"] and q["prompt"] == ["select_account"]  # 이메일은 요청하지 않는다

    def handler(req: httpx.Request):
        if req.url.host == "oauth2.googleapis.com":
            return httpx.Response(200, json={"access_token": "gat"})
        return httpx.Response(200, json={"sub": "1099", "name": "가나다라마바사아자차카타파하가나다라마바사"})

    u = GoogleProvider("gid", "gsecret", mock(handler)).fetch_user("c", REDIRECT)
    assert u.provider_user_id == "1099" and len(u.nickname) == 20


def test_nickname_fallback():
    assert clean_nickname(None) == DEFAULT_NICKNAME
    assert clean_nickname("   ") == DEFAULT_NICKNAME


def test_provider_selection():
    dev = Settings(app_env="local", kakao_client_id="", google_client_id="")
    assert isinstance(get_provider("kakao", dev), FakeProvider)
    assert isinstance(get_provider("kakao", Settings(app_env="local", kakao_client_id="k")), KakaoProvider)
    prod = Settings(app_env="production", kakao_client_id="", google_client_id="")
    assert get_provider("kakao", prod) is None and get_provider("google", prod) is None
    assert prod.cookie_secure is True and dev.cookie_secure is False


def test_fake_provider_rejects_other_codes():
    with pytest.raises(ProviderError):
        FakeProvider("kakao").fetch_user("dev-google-1", REDIRECT)
