"""인증 의존성.

- same_origin: 상태를 바꾸는 요청(POST·PUT·PATCH·DELETE)은 Origin 헤더가 프론트엔드 주소와 같아야 한다.
- current_user_any: 로그인만 확인 (약관 동의 전에도 되는 /api/me, 로그아웃, 약관 동의 저장용).
- current_user: 로그인 + 필수 약관 동의까지 확인 (그 밖의 모든 API).
- block_demo: 데모 사용자가 쓸 수 없는 API.
"""
from urllib.parse import urlsplit

import psycopg
from fastapi import Depends, Request

from ..config import get_settings
from ..db import get_conn
from ..errors import ApiError
from .consents import pending_consents
from .sessions import SESSION_COOKIE, CurrentUser, find_session

UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def _origin_of(url: str) -> str:
    p = urlsplit(url)
    return f"{p.scheme}://{p.netloc}"


def same_origin(request: Request) -> None:
    if request.method not in UNSAFE_METHODS:
        return
    origin = request.headers.get("origin")
    if origin is None or origin != _origin_of(get_settings().public_base_url):
        raise ApiError("FORBIDDEN")


def current_user_any(request: Request, conn: psycopg.Connection = Depends(get_conn)) -> CurrentUser:
    token = request.cookies.get(SESSION_COOKIE)
    user = find_session(conn, token) if token else None
    if user is None:
        raise ApiError("UNAUTHENTICATED")
    return user


def current_user(user: CurrentUser = Depends(current_user_any),
                 conn: psycopg.Connection = Depends(get_conn)) -> CurrentUser:
    if not user.is_demo:  # 데모 사용자는 약관 동의 없이 체험한다 (FR-AUTH-03)
        pending = [c for c in pending_consents(conn, user.id) if c["required"]]
        if pending:
            raise ApiError("CONSENT_REQUIRED", {"pending": pending})
    return user


def block_demo(user: CurrentUser = Depends(current_user_any)) -> CurrentUser:
    if user.is_demo:
        raise ApiError("DEMO_NOT_ALLOWED")
    return user
