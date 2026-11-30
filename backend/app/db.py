"""PostgreSQL 연결.

요청 처리는 연결 풀(get_conn)을 쓴다. 한 요청은 연결 하나, 트랜잭션 하나다: 정상 종료하면 커밋, 오류가 나면 롤백.
"""
from collections.abc import Iterator

import psycopg
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from .config import get_settings

_pool: ConnectionPool | None = None


def open_pool() -> None:
    global _pool
    if _pool is None:
        _pool = ConnectionPool(get_settings().database_url, min_size=1, max_size=10, open=False,
                               kwargs={"row_factory": dict_row})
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
    with _pool.connection() as conn:
        yield conn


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
