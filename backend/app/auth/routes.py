"""로그인·로그아웃 (FR-AUTH-01, FR-AUTH-02).

흐름: 프론트 /login의 버튼 → GET /api/auth/{provider}/login → 제공자 화면 → GET /api/auth/{provider}/callback
→ 세션 쿠키 설정 → 약관 미동의면 /consent, 지역 설정 전이면 /onboarding, 아니면 next 또는 /.
콜백은 브라우저 이동이라 실패해도 JSON을 보내지 않고 /login?error=<코드>로 보낸다.
"""
import logging
import re
import secrets
from urllib.parse import quote, urlencode

import psycopg
from fastapi import APIRouter, Depends, Query, Request, Response
from fastapi.responses import RedirectResponse

from contract.enums import LoginProvider

from ..config import get_settings
from ..db import get_conn
from .consents import pending_consents
from .deps import current_user_any, same_origin
from .providers import ProviderError, get_provider
from .sessions import SESSION_COOKIE, CurrentUser, create_session, revoke_session

log = logging.getLogger("fitcast.auth")
router = APIRouter(prefix="/api/auth", tags=["인증"])

STATE_COOKIE = "fc_oauth"
STATE_MAX_AGE = 600  # 로그인 화면에서 10분 안에 돌아와야 한다
NEXT_PATTERN = r"^/[^/\\].*$|^/$"  # 앱 안의 경로만 (//evil.com 같은 다른 사이트 주소는 거부)


def _redirect_uri(provider: str) -> str:
    return f"{get_settings().public_base_url}/api/auth/{provider}/callback"


def _to_login(error: str) -> RedirectResponse:
    resp = RedirectResponse(f"/login?error={quote(error)}", status_code=302)
    resp.delete_cookie(STATE_COOKIE, path="/api/auth")
    return resp


@router.get("/{provider}/login", status_code=302, summary="소셜 로그인 시작")
def login_start(provider: LoginProvider,
                next: str | None = Query(None, max_length=200, pattern=NEXT_PATTERN)) -> RedirectResponse:
    settings = get_settings()
    p = get_provider(provider.value, settings)
    if p is None:
        return _to_login("provider_unavailable")
    state = secrets.token_urlsafe(24)
    resp = RedirectResponse(p.authorize_url(state, _redirect_uri(provider.value)), status_code=302)
    # state, 제공자, 돌아갈 경로를 짧은 수명 쿠키에 둔다. 제공자에서 돌아오는 이동에도 실리도록 SameSite=Lax.
    resp.set_cookie(STATE_COOKIE, f"{state}|{provider.value}|{next or '/'}", max_age=STATE_MAX_AGE,
                    httponly=True, secure=settings.cookie_secure, samesite="lax", path="/api/auth")
    return resp


@router.get("/{provider}/callback", status_code=302, summary="소셜 로그인 콜백")
def login_callback(request: Request, provider: LoginProvider,
                   code: str | None = Query(None, max_length=2048),
                   state: str | None = Query(None, max_length=200),
                   error: str | None = Query(None, max_length=200),
                   conn: psycopg.Connection = Depends(get_conn)) -> RedirectResponse:
    settings = get_settings()
    saved = (request.cookies.get(STATE_COOKIE) or "").split("|", 2)
    if error:  # 사용자가 제공자 화면에서 취소함
        return _to_login("cancelled")
    if len(saved) != 3 or not state or not secrets.compare_digest(saved[0], state) or saved[1] != provider.value:
        return _to_login("state_mismatch")
    next_path = saved[2] if re.fullmatch(NEXT_PATTERN, saved[2]) else "/"
    p = get_provider(provider.value, settings)
    if p is None or not code:
        return _to_login("provider_unavailable")
    try:
        pu = p.fetch_user(code, _redirect_uri(provider.value))
    except ProviderError as e:
        log.warning("로그인 실패: %s", e)
        return _to_login("provider_error")

    row = conn.execute(
        "SELECT id FROM users WHERE auth_provider = %s AND provider_user_id = %s AND deleted_at IS NULL",
        (provider.value, pu.provider_user_id),
    ).fetchone()
    if row is None:
        row = conn.execute(
            "INSERT INTO users (auth_provider, provider_user_id, nickname, last_login_at) "
            "VALUES (%s, %s, %s, now()) RETURNING id",
            (provider.value, pu.provider_user_id, pu.nickname),
        ).fetchone()
    else:
        conn.execute("UPDATE users SET last_login_at = now() WHERE id = %s", (row["id"],))
    user_id = row["id"]
    token = create_session(conn, user_id, settings.session_days)

    if pending_consents(conn, user_id):
        target = "/consent?" + urlencode({"next": next_path})
    elif conn.execute("SELECT 1 FROM user_preferences WHERE user_id = %s", (user_id,)).fetchone() is None:
        target = "/onboarding"
    else:
        target = next_path
    conn.commit()  # 응답(쿠키)을 보내기 전에 사용자와 세션을 확정한다
    resp = RedirectResponse(target, status_code=302)
    resp.delete_cookie(STATE_COOKIE, path="/api/auth")
    resp.set_cookie(SESSION_COOKIE, token, max_age=settings.session_days * 86400, httponly=True,
                    secure=settings.cookie_secure, samesite="lax", path="/")
    return resp


@router.post("/logout", status_code=204, summary="로그아웃", dependencies=[Depends(same_origin)])
def logout(user: CurrentUser = Depends(current_user_any),
           conn: psycopg.Connection = Depends(get_conn)) -> Response:
    revoke_session(conn, user.session_id)
    conn.commit()
    resp = Response(status_code=204)
    resp.delete_cookie(SESSION_COOKIE, path="/", secure=get_settings().cookie_secure, httponly=True,
                       samesite="lax")
    return resp


def dev_router() -> APIRouter:
    """개발용 가짜 제공자 화면 (local·ci 전용, 운영 환경에는 등록하지 않는다)."""
    r = APIRouter(prefix="/api/auth/dev", tags=["개발용"], include_in_schema=False)

    @r.get("/{provider}/authorize")
    def fake_authorize(provider: LoginProvider, state: str = Query(max_length=200),
                       user: int = Query(1, ge=1, le=9)) -> RedirectResponse:
        q = urlencode({"code": f"dev-{provider.value}-{user}", "state": state})
        return RedirectResponse(f"/api/auth/{provider.value}/callback?{q}", status_code=302)

    return r
