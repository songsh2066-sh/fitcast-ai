"""Anthropic Messages API 호출.

SDK 대신 이미 쓰고 있는 httpx로 직접 부른다. 의존성을 늘리지 않고, 요청·응답을 그대로 볼 수 있어서다.
- 키는 서버 환경 변수(ANTHROPIC_API_KEY)에만 두고 로그·오류 메시지에 남기지 않는다.
- 계정에 묶인 키(sk-ant-usr-…)는 anthropic-workspace-id 헤더가 있어야 하므로 설정에 있으면 함께 보낸다.
"""
import json
import time
from dataclasses import dataclass, field
from typing import Any

import httpx

from ..config import Settings, get_settings

API_VERSION = "2023-06-01"


class AiError(Exception):
    """모델 호출 실패. code는 기록용 짧은 값(timeout, http_429, bad_response 등)."""

    def __init__(self, code: str, detail: str = ""):
        super().__init__(f"{code} {detail}".strip())
        self.code = code
        self.detail = detail


@dataclass
class Usage:
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0

    @classmethod
    def from_api(cls, u: dict[str, Any] | None) -> "Usage":
        u = u or {}
        return cls(int(u.get("input_tokens") or 0), int(u.get("output_tokens") or 0),
                   int(u.get("cache_read_input_tokens") or 0), int(u.get("cache_creation_input_tokens") or 0))


@dataclass
class Reply:
    model: str
    content: list[dict[str, Any]]
    usage: Usage
    total_ms: int
    stop_reason: str | None = None
    raw: dict[str, Any] = field(default_factory=dict, repr=False)

    def json_output(self) -> dict[str, Any]:
        """구조화 출력(output_config.format)의 답. 생각(thinking) 블록 뒤의 마지막 텍스트 블록이 JSON이다."""
        if self.stop_reason == "max_tokens":
            raise AiError("bad_response", "max_tokens에 걸려 답이 잘림")
        texts = [b.get("text", "") for b in self.content if b.get("type") == "text"]
        if not texts:
            raise AiError("bad_response", f"텍스트 답이 없음 (stop_reason={self.stop_reason})")
        try:
            data = json.loads(texts[-1])
        except ValueError:
            raise AiError("bad_response", "JSON이 아님") from None
        if not isinstance(data, dict):
            raise AiError("bad_response", "JSON 객체가 아님")
        return data


class AnthropicClient:
    def __init__(self, settings: Settings | None = None, transport: httpx.BaseTransport | None = None):
        s = settings or get_settings()
        if not s.ai_enabled:
            raise AiError("not_configured", "ANTHROPIC_API_KEY가 없음")
        assert s.anthropic_api_key is not None
        headers = {"x-api-key": s.anthropic_api_key.get_secret_value().strip(), "anthropic-version": API_VERSION,
                   "content-type": "application/json"}
        if s.anthropic_workspace_id.strip():
            headers["anthropic-workspace-id"] = s.anthropic_workspace_id.strip()
        self._http = httpx.Client(base_url=s.anthropic_base_url.rstrip("/"), headers=headers,
                                  timeout=httpx.Timeout(s.ai_timeout_seconds, connect=10.0), transport=transport)

    def close(self) -> None:
        self._http.close()

    def messages(self, *, model: str, max_tokens: int, messages: list[dict[str, Any]], system: Any = None,
                 tools: list[dict[str, Any]] | None = None, tool_choice: dict[str, Any] | None = None,
                 output_config: dict[str, Any] | None = None) -> Reply:
        # 5.5 세대 모델은 temperature를 받지 않고, Sonnet·Opus 5.5는 강제 도구 호출(tool_choice tool·any)을 받지 않는다.
        # 형식이 정해진 답은 output_config.format(구조화 출력)으로, 생각의 양은 output_config.effort로 정한다.
        body: dict[str, Any] = {"model": model, "max_tokens": max_tokens, "messages": messages}
        if system is not None:
            body["system"] = system
        if tools:
            body["tools"] = tools
        if tool_choice:
            body["tool_choice"] = tool_choice
        if output_config:
            body["output_config"] = output_config
        started = time.perf_counter()
        try:
            r = self._http.post("/v1/messages", json=body)
        except httpx.TimeoutException:
            raise AiError("timeout") from None
        except httpx.HTTPError as e:
            raise AiError("network", type(e).__name__) from None
        ms = int((time.perf_counter() - started) * 1000)
        if r.status_code != 200:
            # 응답 본문에는 키가 들어 있지 않다. 오류 종류와 메시지만 남긴다.
            try:
                err = r.json().get("error", {})
                detail = f"{err.get('type', '')}: {err.get('message', '')}"[:300]
            except ValueError:
                detail = r.text[:200]
            raise AiError(f"http_{r.status_code}", detail)
        data = r.json()
        return Reply(model=data.get("model", model), content=data.get("content") or [],
                     usage=Usage.from_api(data.get("usage")), total_ms=ms, stop_reason=data.get("stop_reason"),
                     raw=data)
