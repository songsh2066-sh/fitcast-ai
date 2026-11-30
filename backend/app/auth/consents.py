"""약관 동의 (FR-AUTH-01, NFR-13).

현재 버전의 이용약관, 개인정보 처리방침, 위치정보 이용 동의가 모두 필수다. 약관을 고치면 버전을 올리고,
아직 새 버전에 동의하지 않은 사용자는 다른 API를 쓰기 전에 다시 동의한다.
"""
from uuid import UUID

import psycopg

CONSENT_VERSION = "2026-11"
CURRENT_CONSENTS = [
    {"type": "terms", "version": CONSENT_VERSION, "required": True, "url": f"/legal/terms/{CONSENT_VERSION}"},
    {"type": "privacy", "version": CONSENT_VERSION, "required": True, "url": f"/legal/privacy/{CONSENT_VERSION}"},
    {"type": "location", "version": CONSENT_VERSION, "required": True,
     "url": f"/legal/location/{CONSENT_VERSION}"},
]


def pending_consents(conn: psycopg.Connection, user_id: UUID) -> list[dict]:
    rows = conn.execute(
        "SELECT consent_type, version FROM user_consents WHERE user_id = %s AND withdrawn_at IS NULL",
        (user_id,),
    ).fetchall()
    agreed = {(r["consent_type"], r["version"]) for r in rows}
    return [c for c in CURRENT_CONSENTS if (c["type"], c["version"]) not in agreed]


def record_consents(conn: psycopg.Connection, user_id: UUID, items: list[tuple[str, str]]) -> None:
    for consent_type, version in items:
        conn.execute(
            "INSERT INTO user_consents (user_id, consent_type, version) VALUES (%s, %s, %s) "
            "ON CONFLICT (user_id, consent_type, version) DO NOTHING",
            (user_id, consent_type, version),
        )
