"""API 계약을 OpenAPI 3.1 문서(JSON, YAML)로 내보낸다.

사용법 (backend 폴더에서): python -m scripts.export_openapi ../docs/api
"""
import json
import sys
from pathlib import Path

import yaml
from pydantic.json_schema import models_json_schema

from contract.app import API_VERSION, app
from contract.errors import CATALOG
from contract.sse import EVENTS

INFO_DESCRIPTION = """\
FitCast AI 프론트엔드(Next.js)와 백엔드(FastAPI)가 지킬 API 계약이다. 2일차 산출물(v1.1: 2026-11-17 결정 반영)이며
PRD v1.2 10장과 DB 설계서 v1.1(스키마 v1.0)을 기준으로 한다. 공통 규칙은 API 명세서 2장에 있고, 요약은 다음과 같다.

- 경로: 모든 API는 /api 아래. 프론트엔드가 같은 도메인에서 백엔드로 전달하므로 CORS를 쓰지 않는다.
- 인증: 세션 쿠키 fc_session (HttpOnly, Secure, SameSite=Lax, 30일). 상태를 바꾸는 요청은 Origin 헤더를 검사한다.
- 형식: JSON(UTF-8). 시각은 ISO 8601 UTC(Z), 날짜는 YYYY-MM-DD, 시각만은 HH:MM(Asia/Seoul). ID는 UUID.
- 오류: {code, message, details, request_id}. code는 x-error-catalog 목록의 값.
- 목록: {items, next_cursor}. 커서 방식, 기본 30개.
- 재시도: 아이템 저장과 메시지 전송은 클라이언트가 만든 ID로 중복을 막는다. 코디 확정은 같은 코디면 200.
- 한도: 초과 시 429와 Retry-After 헤더.
"""

TAGS = [
    ("인증", "소셜 로그인, 로그아웃, 데모 체험"),
    ("사용자", "내 정보, 약관 동의, 추천 설정, 계정 삭제"),
    ("지역·날씨", "지역 검색, 현재 위치, 날씨"),
    ("옷장", "사진 업로드, 자동 태깅, 아이템 관리"),
    ("코디", "오늘의 코디, 코디 상세, 아이템 교체, 확정"),
    ("대화", "스타일리스트 채팅과 SSE 스트리밍"),
    ("운영", "상태 확인"),
    ("기록·피드백 (v1.1)", "착용 기록, 피드백, 메모리, 알림, 내보내기"),
    ("쇼핑 (v2)", "부족 의류 진단, 상품 추천, 가상 아이템"),
]


def build() -> dict:
    spec = app.openapi()
    spec["info"]["description"] = INFO_DESCRIPTION
    spec["info"]["version"] = API_VERSION
    spec["servers"] = [{"url": "/", "description": "프론트엔드와 같은 도메인"}]
    spec["tags"] = [{"name": n, "description": d} for n, d in TAGS]

    # 세션 쿠키 보안 스키마 이름 정리
    schemes = spec["components"].get("securitySchemes", {})
    if "APIKeyCookie" in schemes:
        schemes["session"] = schemes.pop("APIKeyCookie")
        for path in spec["paths"].values():
            for op in path.values():
                # 인증이 필요 없는 엔드포인트는 security: []로 명시한다
                op["security"] = [{"session": []}] if "security" in op else []

    # SSE 이벤트 스키마를 components에 추가하고 스트리밍 응답에 연결
    _, defs = models_json_schema([(m, "serialization") for m in EVENTS.values()],
                                 ref_template="#/components/schemas/{model}")
    for name, schema in defs.get("$defs", {}).items():
        spec["components"]["schemas"].setdefault(name, schema)
    event_refs = {ev: {"$ref": f"#/components/schemas/{model.__name__}"} for ev, model in EVENTS.items()}
    op = spec["paths"]["/api/chat/sessions/{session_id}/messages"]["post"]
    op["responses"]["200"] = {
        "description": "SSE 스트림. 각 이벤트는 'event: <이름>'과 'data: <JSON>' 줄로 이루어진다. "
                       "data의 형식은 이벤트 이름에 따라 x-sse-events의 스키마를 따른다.",
        "content": {"text/event-stream": {"schema": {"$ref": "#/components/schemas/ChatStreamEvent"}}},
    }
    # 스트림의 이벤트 하나 = event 이름 + data(JSON). 이름으로 data 형식이 정해진다.
    spec["components"]["schemas"]["ChatStreamEvent"] = {
        "title": "ChatStreamEvent",
        "description": "SSE 이벤트 하나. 전송 형식은 'event: <event>' 줄과 'data: <data의 JSON>' 줄, 빈 줄이다. "
                       "스트림은 message_start로 시작해 done으로 끝나며, 15초마다 ': ping' 주석 줄을 보낸다.",
        "oneOf": [
            {"type": "object", "title": f"{ev} 이벤트",
             "properties": {"event": {"const": ev}, "data": {"$ref": f"#/components/schemas/{model.__name__}"}},
             "required": ["event", "data"], "additionalProperties": False}
            for ev, model in EVENTS.items()
        ],
    }
    op["x-sse-events"] = event_refs
    # 스트림을 시작하기 전에 나는 오류는 일반 JSON 응답이다 (FastAPI는 response_class의 형식을 그대로 붙인다)
    for status, resp in op["responses"].items():
        if status != "200" and "text/event-stream" in resp.get("content", {}):
            resp["content"] = {"application/json": resp["content"].pop("text/event-stream")}

    # 오류 코드 목록
    spec["x-error-catalog"] = [
        {"code": c, "status": e.status, "meaning": e.meaning, "message": e.message,
         "retryable": e.retryable, **({"details": e.details} if e.details else {})}
        for c, e in CATALOG.items()
    ]
    return spec


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    spec = build()
    (out / "openapi.json").write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "openapi.yaml").write_text(yaml.safe_dump(spec, allow_unicode=True, sort_keys=False, width=120),
                                      encoding="utf-8")
    n_ops = sum(1 for p in spec["paths"].values() for m in p if m in ("get", "post", "put", "patch", "delete"))
    print(f"paths={len(spec['paths'])} operations={n_ops} schemas={len(spec['components']['schemas'])}")
