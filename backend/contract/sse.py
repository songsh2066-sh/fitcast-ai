"""채팅 응답 스트림(SSE) 이벤트.

형식: 각 이벤트는 `event: <이름>` 줄과 `data: <JSON>` 줄, 빈 줄로 끝난다.
연결 유지용으로 15초마다 `: ping` 주석 줄을 보낸다.
순서: message_start → (tool_start, tool_end, text_delta, clarify, outfit_cards, product_cards)* → done
오류가 나면 error 다음에 done(status=error)을 보내고 스트림을 닫는다.
"""
from typing import Literal, Optional
from uuid import UUID

from pydantic import Field

from .errors import ErrorCode
from .schemas import Model, Outfit, Product


class MessageStartEvent(Model):
    """스트림 첫 이벤트. 저장된 사용자 메시지와 새 응답 메시지의 ID."""
    user_message_id: UUID
    assistant_message_id: UUID


class ToolStartEvent(Model):
    """도구 호출 시작. 진행 칩을 추가한다."""
    call_id: str
    name: str = Field(examples=["search_wardrobe"])
    label: str = Field(examples=["옷장 살펴보는 중"])


class ToolEndEvent(Model):
    """도구 호출 끝. 진행 칩을 완료·실패로 바꾼다."""
    call_id: str
    name: str
    status: Literal["done", "failed"]
    duration_ms: int = Field(ge=0)


class TextDeltaEvent(Model):
    """답변 텍스트 조각. 말풍선에 이어 붙인다."""
    text: str


class OutfitCardsEvent(Model):
    """서버 검증을 통과한 코디 1~3안. 스켈레톤을 카드로 바꾼다."""
    outfits: list[Outfit] = Field(min_length=1, max_length=3)


class ProductCardsEvent(Model):
    """상품 카드 (v2)."""
    products: list[Product] = Field(min_length=1, max_length=5)


class ClarifyEvent(Model):
    """되묻기. 선택지 칩을 누르면 그 문구를 새 메시지로 보낸다."""
    question: str
    options: list[str] = Field(min_length=2, max_length=4)


class ErrorEvent(Model):
    """스트림 도중 오류."""
    code: ErrorCode
    message: str
    retryable: bool


class DoneEvent(Model):
    """마지막 이벤트. 입력창을 다시 활성화한다."""
    assistant_message_id: UUID
    status: Literal["complete", "cancelled", "error"]


EVENTS: dict[str, type[Model]] = {
    "message_start": MessageStartEvent,
    "tool_start": ToolStartEvent,
    "tool_end": ToolEndEvent,
    "text_delta": TextDeltaEvent,
    "outfit_cards": OutfitCardsEvent,
    "product_cards": ProductCardsEvent,
    "clarify": ClarifyEvent,
    "error": ErrorEvent,
    "done": DoneEvent,
}

# PRD 9장 스트리밍 이벤트 표에 있던 이름 (message_start는 2일차에 추가)
PRD_EVENTS = {"tool_start", "tool_end", "text_delta", "outfit_cards", "product_cards", "clarify", "error", "done"}

# 문서와 테스트에 쓰는 예시 스트림
EXAMPLE_STREAM: list[tuple[str, dict]] = [
    ("message_start", {"user_message_id": "6f1d2c4e-1a7b-4c2e-9d55-0b8e2f3a9c01",
                       "assistant_message_id": "8a2e3b5f-2b8c-4d3f-8e66-1c9f3a4b0d12"}),
    ("tool_start", {"call_id": "t1", "name": "get_weather", "label": "날씨 확인 중"}),
    ("tool_end", {"call_id": "t1", "name": "get_weather", "status": "done", "duration_ms": 420}),
    ("tool_start", {"call_id": "t2", "name": "search_wardrobe", "label": "옷장 살펴보는 중"}),
    ("tool_end", {"call_id": "t2", "name": "search_wardrobe", "status": "done", "duration_ms": 85}),
    ("tool_start", {"call_id": "t3", "name": "present_outfits", "label": "조합 고르는 중"}),
    ("tool_end", {"call_id": "t3", "name": "present_outfits", "status": "done", "duration_ms": 40}),
    ("text_delta", {"text": "저녁 체감 온도가 3°C까지 내려가서 "}),
    ("text_delta", {"text": "울 코트를 중심으로 골랐어요."}),
    ("done", {"assistant_message_id": "8a2e3b5f-2b8c-4d3f-8e66-1c9f3a4b0d12", "status": "complete"}),
]
