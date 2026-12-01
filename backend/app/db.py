"""PostgreSQL 연결.

요청 처리는 연결 풀(get_conn)을 쓴다. 한 요청은 연결 하나, 트랜잭션 하나다: 정상 종료하면 커밋, 오류가 나면 롤백.

DB가 꺼져 있으면(예: PC를 다시 켠 뒤 Docker를 아직 켜지 않음) 30초씩 기다리지 않고 5초 안에
DB_UNAVAILABLE 안내를 돌려준다(화면은 8초 제한이 있다). 빌려줄 때 연결이 살아 있는지 확인해,
DB를 다시 켠 뒤에도 끊어진 연결을 쓰지 않는다.
"""
import logging
from collections.abc import Iterator

import psycopg
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool, PoolTimeout

from .config import get_settings
from .errors import ApiError

log = logging.getLogger("fitcast.db")
POOL_WAIT_SECONDS = 5
CONNECT_TIMEOUT_SECONDS = 4

_pool: ConnectionPool | None = None


def open_pool() -> None:
    global _pool
    if _pool is None:
        _pool = ConnectionPool(get_settings().database_url, min_size=1, max_size=10, open=False,
                               timeout=POOL_WAIT_SECONDS, check=ConnectionPool.check_connection,
                               kwargs={"row_factory": dict_row, "connect_timeout": CONNECT_TIMEOUT_SECONDS})
        _pool.open(wait=False)


def close_pool() -> None:
    global _pool
    if _pool is not None:
        _pool.close()
        _pool = None


def get_conn() -> Iterator[psycopg.Connection]:
    """FastAPI 의존성: 요청마다 풀에서 연결 하나를 빌려 트랜잭션으로 쓴다."""
    if _pool is None:
        open_pool()
    assert _pool is not None
    try:
        with _pool.connection() as conn:
            yield conn
    except PoolTimeout:
        # 긴 오류 대신 한 줄로 남기고, 화면에는 무엇을 하면 되는지 알려 준다
        log.warning("DB에 연결하지 못했습니다 (%s초). Docker의 DB가 켜져 있는지 확인하세요: docker compose ps",
                    POOL_WAIT_SECONDS)
        raise ApiError("DB_UNAVAILABLE") from None


def ping(timeout: float = 2.0) -> bool:
    """DB에 연결해 SELECT 1이 되면 True (상태 확인용, 풀을 쓰지 않음)."""
    try:
        with psycopg.connect(get_settings().database_url, connect_timeout=int(max(1, timeout))) as conn:
            conn.execute("SELECT 1")
        return True
    except psycopg.Error:
        return False


def table_names() -> list[str]:
    """public 스키마의 테이블 이름 (스키마 적용 확인용)."""
    with psycopg.connect(get_settings().database_url) as conn:
        rows = conn.execute(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_schema = 'public' AND table_type = 'BASE TABLE' ORDER BY 1"
        ).fetchall()
    return [r[0] for r in rows]
