"""모델 단가 (달러, 100만 토큰당). Anthropic 가격 페이지 기준 2026-12-01 확인.

- Haiku 5.5는 프롬프트 10만 토큰 이하일 때 단가다 (넘으면 5배). 태깅 요청은 수천 토큰이라 해당하지 않는다.
- 모르는 모델은 가장 비싼 단가로 계산해 예산을 넘기지 않게 한다.
"""
from dataclasses import dataclass

from .client import Usage


@dataclass(frozen=True)
class Price:
    input: float
    output: float
    cache_read: float
    cache_write: float  # 5분 캐시 쓰기


PRICES: dict[str, Price] = {
    "claude-haiku-5-5": Price(0.10, 0.50, 0.01, 0.125),
    "claude-sonnet-5-5": Price(2.00, 10.00, 0.10, 2.50),
    "claude-opus-5-5": Price(4.00, 20.00, 0.20, 5.00),
}
FALLBACK = Price(10.00, 50.00, 1.00, 12.50)


def cost_usd(model: str, usage: Usage) -> float:
    p = PRICES.get(model, FALLBACK)
    total = (usage.input_tokens * p.input + usage.output_tokens * p.output
             + usage.cache_read_tokens * p.cache_read + usage.cache_write_tokens * p.cache_write) / 1_000_000
    return round(total, 6)
