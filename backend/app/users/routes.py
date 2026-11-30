"""내 정보와 약관 동의 (FR-AUTH-01, FR-AUTH-02)."""
import psycopg
from fastapi import APIRouter, Depends, Response

from contract.schemas import ConsentsCreate, Me

from ..auth.consents import CURRENT_CONSENTS, pending_consents, record_consents
from ..auth.deps import block_demo, current_user_any, same_origin
from ..auth.sessions import CurrentUser
from ..db import get_conn
from ..errors import ApiError

router = APIRouter(prefix="/api/me", tags=["사용자"])


def build_me(conn: psycopg.Connection, user: CurrentUser) -> Me:
    has_prefs = conn.execute("SELECT 1 FROM user_preferences WHERE user_id = %s", (user.id,)).fetchone()
    count = conn.execute(
        "SELECT count(*) AS n FROM clothing_items WHERE user_id = %s AND status <> 'deleted' AND NOT is_virtual",
        (user.id,),
    ).fetchone()["n"]
    return Me(
        id=user.id, nickname=user.nickname, auth_provider=user.auth_provider, is_demo=user.is_demo,
        email=user.email, demo_expires_at=user.demo_expires_at, created_at=user.created_at,
        onboarding={"pending_consents": [] if user.is_demo else pending_consents(conn, user.id),
                    "has_preferences": has_prefs is not None, "item_count": count},
    )


@router.get("", response_model=Me, summary="내 정보와 온보딩 상태")
def get_me(user: CurrentUser = Depends(current_user_any), conn: psycopg.Connection = Depends(get_conn)) -> Me:
    return build_me(conn, user)


@router.post("/consents", status_code=204, summary="약관 동의 저장", dependencies=[Depends(same_origin)])
def create_consents(body: ConsentsCreate, user: CurrentUser = Depends(block_demo),
                    conn: psycopg.Connection = Depends(get_conn)) -> Response:
    current = {(c["type"], c["version"]) for c in CURRENT_CONSENTS}
    items = [(c.type.value, c.version) for c in body.consents]
    wrong = [i for i, it in enumerate(items) if it not in current]
    if wrong:
        raise ApiError("VALIDATION_FAILED", {"fields": [
            {"loc": ["body", "consents", i, "version"], "message": "현재 버전의 약관이 아니에요."} for i in wrong]})
    record_consents(conn, user.id, items)
    conn.commit()
    return Response(status_code=204)
