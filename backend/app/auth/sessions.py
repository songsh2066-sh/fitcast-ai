"""로그인 세션 (FR-AUTH-02).

쿠키에는 임의 토큰을, DB(auth_sessions)에는 그 SHA-256 해시만 저장한다. 세션은 로그인 후 30일간 유효하다.
"""
import hashlib
import secrets
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

import psycopg

SESSION_COOKIE = "fc_session"


@dataclass(frozen=True)
class CurrentUser:
    id: UUID
    session_id: UUID
    auth_provider: str
    nickname: str
    email: str | None
    demo_expires_at: datetime | None
    created_at: datetime

    @property
    def is_demo(self) -> bool:
        return self.auth_provider == "demo"


def hash_token(token: str) -> bytes:
    return hashlib.sha256(token.encode()).digest()


def create_session(conn: psycopg.Connection, user_id: UUID, days: int) -> str:
    token = secrets.token_urlsafe(32)
    conn.execute(
        "INSERT INTO auth_sessions (user_id, token_hash, expires_at) "
        "VALUES (%s, %s, now() + make_interval(days => %s))",
        (user_id, hash_token(token), days),
    )
    return token


def find_session(conn: psycopg.Connection, token: str) -> CurrentUser | None:
    """유효한 세션의 사용자. 만료·무효화된 세션, 탈퇴 요청한 사용자, 기한이 지난 데모 사용자는 None."""
    row = conn.execute(
        """
        SELECT s.id AS session_id, s.last_seen_at < now() - interval '10 minutes' AS stale,
               u.id, u.auth_provider, u.nickname, u.email, u.demo_expires_at, u.created_at
          FROM auth_sessions s JOIN users u ON u.id = s.user_id
         WHERE s.token_hash = %s AND s.revoked_at IS NULL AND s.expires_at > now()
           AND u.deleted_at IS NULL AND (u.demo_expires_at IS NULL OR u.demo_expires_at > now())
        """,
        (hash_token(token),),
    ).fetchone()
    if row is None:
        return None
    if row["stale"]:  # 마지막 접속 시각은 10분에 한 번만 갱신한다
        conn.execute("UPDATE auth_sessions SET last_seen_at = now() WHERE id = %s", (row["session_id"],))
    return CurrentUser(row["id"], row["session_id"], row["auth_provider"], row["nickname"], row["email"],
                       row["demo_expires_at"], row["created_at"])


def revoke_session(conn: psycopg.Connection, session_id: UUID) -> None:
    conn.execute("UPDATE auth_sessions SET revoked_at = now() WHERE id = %s AND revoked_at IS NULL",
                 (session_id,))
