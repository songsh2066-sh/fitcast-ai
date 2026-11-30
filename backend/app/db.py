"""PostgreSQL 연결.

4일차에는 상태 확인용 연결만 둔다. 요청 처리용 연결 풀은 5일차(로그인)부터 쓴다.
"""
import psycopg

from .config import get_settings


def ping(timeout: float = 2.0) -> bool:
    """DB에 연결해 SELECT 1이 되면 True."""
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
