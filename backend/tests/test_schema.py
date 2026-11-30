"""DB 스키마 적용 확인 (DB가 없으면 건너뛴다)."""
import pytest

from app import db

EXPECTED_TABLES = {
    "users", "user_consents", "auth_sessions", "user_preferences",
    "clothing_subcategories", "product_candidates", "clothing_items",
    "chat_sessions", "chat_messages",
    "outfits", "outfit_items", "wear_logs", "feedbacks", "user_memories",
    "weather_cache", "llm_usage", "push_subscriptions",
}

pytestmark = pytest.mark.skipif(not db.ping(), reason="DB 연결 없음")


def test_all_tables_exist():
    assert EXPECTED_TABLES <= set(db.table_names())


def test_subcategory_seed_loaded():
    import psycopg

    from app.config import get_settings

    with psycopg.connect(get_settings().database_url) as conn:
        n = conn.execute("SELECT count(*) FROM clothing_subcategories").fetchone()[0]
    assert n == 31  # 세부 종류 31종 (DB 설계서 v1.1)
