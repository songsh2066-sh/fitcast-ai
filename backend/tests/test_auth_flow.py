"""로그인·세션·로그아웃 흐름 (FR-AUTH-01, FR-AUTH-02). 개발용 가짜 제공자로 실제 콜백까지 지난다."""
import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app import errors
from app.auth.deps import current_user
from app.auth.sessions import SESSION_COOKIE, hash_token
from contract.schemas import ErrorResponse, Me
from tests.conftest import ORIGIN, agree_all, login, sql


@pytest.mark.parametrize("provider", ["kakao", "google"])
def test_new_user_goes_to_consent_then_onboarding(client, provider):
    r = login(client, provider)
    assert r.status_code == 302
    assert r.headers["location"] == "/consent?next=%2F"
    token = client.cookies.get(SESSION_COOKIE)
    assert token

    # 세션 쿠키 설정: HttpOnly, SameSite=Lax, 30일
    set_cookie = [h for h in r.headers.get_list("set-cookie") if h.startswith(SESSION_COOKIE)][0].lower()
    assert "httponly" in set_cookie and "samesite=lax" in set_cookie and "max-age=2592000" in set_cookie

    # DB에는 토큰 해시만 있다
    rows = sql("SELECT token_hash FROM auth_sessions")
    assert len(rows) == 1 and bytes(rows[0][0]) == hash_token(token)
    assert token.encode() not in bytes(rows[0][0])

    me = Me.model_validate(client.get("/api/me").json())
    assert me.auth_provider.value == provider and not me.is_demo
    assert me.nickname.startswith("테스트")
    assert {c.type.value for c in me.onboarding.pending_consents} == {"terms", "privacy", "location"}
    assert me.onboarding.has_preferences is False and me.onboarding.item_count == 0

    assert agree_all(client).status_code == 204
    assert client.get("/api/me").json()["onboarding"]["pending_consents"] == []

    # 다시 로그인하면 같은 사용자, 약관은 끝났으니 온보딩으로
    r = login(client, provider)
    assert r.headers["location"] == "/onboarding"
    assert sql("SELECT count(*) FROM users")[0][0] == 1


def test_existing_user_goes_to_next(client):
    login(client, "google", next_path="/my")
    agree_all(client)
    user_id = client.get("/api/me").json()["id"]
    sql("INSERT INTO user_preferences (user_id, region_name, grid_x, grid_y) "
        "VALUES (%s, '서울 마포구 망원동', 59, 127)", (user_id,))
    r = login(client, "google", next_path="/my")
    assert r.headers["location"] == "/my"


def test_kakao_and_google_are_different_users(client):
    login(client, "kakao")
    login(client, "google")
    assert sql("SELECT count(*) FROM users")[0][0] == 2


def test_logout_revokes_session(client):
    login(client, "kakao")
    token = client.cookies.get(SESSION_COOKIE)

    assert client.post("/api/auth/logout").status_code == 403  # Origin 없음
    r = client.post("/api/auth/logout", headers=ORIGIN)
    assert r.status_code == 204
    assert client.cookies.get(SESSION_COOKIE) is None

    r = client.get("/api/me")
    assert r.status_code == 401
    err = ErrorResponse.model_validate(r.json())
    assert err.code.value == "UNAUTHENTICATED" and err.request_id.startswith("req_")

    # 지운 쿠키를 다시 넣어도 무효
    client.cookies.set(SESSION_COOKIE, token)
    assert client.get("/api/me").status_code == 401
    assert sql("SELECT revoked_at IS NOT NULL FROM auth_sessions")[0][0] is True


def test_expired_session_and_deleted_user(client):
    login(client, "kakao")
    sql("UPDATE auth_sessions SET created_at = now() - interval '31 days', expires_at = now() - interval '1 day'")
    assert client.get("/api/me").status_code == 401

    login(client, "kakao")
    assert client.get("/api/me").status_code == 200
    sql("UPDATE users SET deleted_at = now()")
    assert client.get("/api/me").status_code == 401


def test_callback_rejects_bad_state_and_cancel(client):
    r = client.get("/api/auth/kakao/callback", params={"code": "dev-kakao-1", "state": "forged"})
    assert r.headers["location"] == "/login?error=state_mismatch"

    client.get("/api/auth/kakao/login")
    r = client.get("/api/auth/kakao/callback", params={"error": "access_denied", "state": "x"})
    assert r.headers["location"] == "/login?error=cancelled"

    # 카카오로 시작하고 구글 콜백으로 돌아오면 거부
    start = client.get("/api/auth/kakao/login").headers["location"]
    state = start.split("state=")[1]
    r = client.get("/api/auth/google/callback", params={"code": "dev-google-1", "state": state})
    assert r.headers["location"] == "/login?error=state_mismatch"
    assert sql("SELECT count(*) FROM users")[0][0] == 0


@pytest.mark.parametrize("bad", ["//evil.example.com", "https://evil.example.com", "evil", "/\\evil"])
def test_login_rejects_outside_next(client, bad):
    r = client.get("/api/auth/kakao/login", params={"next": bad})
    assert r.status_code == 422
    assert r.json()["code"] == "VALIDATION_FAILED"


def test_unknown_provider(client):
    assert client.get("/api/auth/naver/login").status_code == 422


def test_consents_validation(client):
    login(client, "kakao")
    r = client.post("/api/me/consents", json={"consents": [{"type": "terms", "version": "2020-01"}]}, headers=ORIGIN)
    assert r.status_code == 422 and r.json()["details"]["fields"][0]["loc"][-1] == "version"
    r = client.post("/api/me/consents", json={"consents": [{"type": "terms", "version": "2026-11"}]})
    assert r.status_code == 403 and r.json()["code"] == "FORBIDDEN"
    # 같은 동의를 두 번 보내도 한 번만 기록
    for _ in range(2):
        assert client.post("/api/me/consents", json={"consents": [{"type": "terms", "version": "2026-11"}]},
                           headers=ORIGIN).status_code == 204
    assert sql("SELECT count(*) FROM user_consents")[0][0] == 1


def test_consent_required_blocks_other_apis(client):
    """약관 동의 전에는 current_user를 쓰는 API가 CONSENT_REQUIRED로 막힌다."""
    probe = FastAPI()
    errors.install(probe)

    @probe.get("/probe")
    def _probe(user=Depends(current_user)):
        return {"ok": True}

    login(client, "kakao")
    with TestClient(probe) as pc:
        pc.cookies.set(SESSION_COOKIE, client.cookies.get(SESSION_COOKIE))
        r = pc.get("/probe")
        assert r.status_code == 403 and r.json()["code"] == "CONSENT_REQUIRED"
        assert len(r.json()["details"]["pending"]) == 3
        agree_all(client)
        assert pc.get("/probe").status_code == 200
