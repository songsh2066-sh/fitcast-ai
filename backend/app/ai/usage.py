"""AI 사용량 기록과 월 예산 상한 (NFR-18).

- 호출마다 llm_usage에 모델, 토큰, 비용, 걸린 시간을 남긴다. 사진·대화 내용은 저장하지 않는다.
- 이번 달(한국 시간) 비용 합계가 MONTHLY_BUDGET_USD 이상이면 AI 기능을 503 AI_BUDGET_EXCEEDED로 막는다.
"""
import uuid

import psycopg

from ..config import get_settings
from ..errors import ApiError
from .client import Usage
from .pricing import cost_usd


def record(conn: psycopg.Connection, *, user_id: uuid.UUID | None, purpose: str, model: str,
           usage: Usage | None, total_ms: int | None, error_code: str | None = None) -> float:
    u = usage or Usage()
    cost = cost_usd(model, u)
    conn.execute(
        "INSERT INTO llm_usage (user_id, purpose, model, input_tokens, output_tokens, cache_read_tokens,"
        " cache_write_tokens, cost_usd, total_ms, error_code) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
        (user_id, purpose, model, u.input_tokens, u.output_tokens, u.cache_read_tokens, u.cache_write_tokens,
         cost, total_ms, error_code[:50] if error_code else None))
    return cost


def month_spend(conn: psycopg.Connection) -> float:
    row = conn.execute(
        "SELECT coalesce(sum(cost_usd), 0) AS total FROM llm_usage"
        " WHERE created_at >= date_trunc('month', now() AT TIME ZONE 'Asia/Seoul') AT TIME ZONE 'Asia/Seoul'"
    ).fetchone()
    value = row["total"] if isinstance(row, dict) else row[0]
    return float(value)


def check_budget(conn: psycopg.Connection) -> None:
    limit = get_settings().monthly_budget_usd
    if month_spend(conn) >= limit:
        raise ApiError("AI_BUDGET_EXCEEDED")
