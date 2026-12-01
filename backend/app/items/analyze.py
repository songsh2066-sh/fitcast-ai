"""POST /api/items/analyze: 업로드한 사진 한 장 자동 태깅 (FR-WRD-02, SCR-210 → SCR-211).

- 본인이 올린 업로드 키만 분석한다. 없거나 남의 키면 404 UPLOAD_NOT_FOUND (있는지 여부를 알려 주지 않는다).
- 결과는 업로드 폴더에 analysis.json으로 남겨, 같은 사진을 다시 분석해도 모델을 다시 부르지 않는다
  (재시도 안전, 비용 0).
  하루 분석 수는 업로드 한도(하루 100장)로 함께 제한된다.
- 모델 호출마다 llm_usage에 토큰·비용·시간을 남기고, 이번 달 비용이 상한 이상이면 503 AI_BUDGET_EXCEEDED.
- 모델 호출이 실패하면 503 AI_UNAVAILABLE (다시 시도 가능).
"""
import json
import uuid
from functools import lru_cache

import psycopg
from fastapi import APIRouter, Depends

from contract.schemas import AnalyzeRequest, AnalyzeResult, ItemAttributes, ItemSummary

from ..ai import usage
from ..ai.client import AnthropicClient
from ..auth.deps import block_demo, current_user, same_origin
from ..auth.sessions import CurrentUser
from ..config import get_settings
from ..db import get_conn
from ..errors import ApiError
from ..storage import InvalidKey, LocalStorage, check_key, get_storage
from .tagging import FakeTagger, Tagger, TaggingFailed
from .uploads import RAW_SUFFIXES, derived_keys

router = APIRouter(prefix="/api/items", tags=["옷장"])

DUPLICATE_MAX_DISTANCE = 10  # dHash 64비트 중 다른 비트 수. 이 이하면 '비슷한 옷' 후보


@lru_cache
def _client() -> AnthropicClient:
    return AnthropicClient()


def get_tagger() -> Tagger | FakeTagger:
    settings = get_settings()
    if settings.ai_enabled:
        return Tagger(_client())
    if settings.is_dev:
        return FakeTagger()  # 키 없이도 화면 흐름을 확인할 수 있게 (로컬·CI만)
    raise ApiError("AI_UNAVAILABLE")


def analysis_key(upload_key: str) -> str:
    return upload_key.rsplit(".", 1)[0] + "/analysis.json"


def own_upload(storage: LocalStorage, user_id: uuid.UUID, upload_key: str) -> dict:
    """본인 업로드이고 변환까지 끝났으면 meta를 돌려준다."""
    try:
        check_key(upload_key)
    except InvalidKey:
        raise ApiError("UPLOAD_NOT_FOUND") from None
    if not upload_key.startswith(f"tmp/{user_id}/") or not upload_key.endswith(RAW_SUFFIXES):
        raise ApiError("UPLOAD_NOT_FOUND")
    meta_key = derived_keys(upload_key)["meta"]
    if not storage.exists(upload_key) or not storage.exists(meta_key):
        raise ApiError("UPLOAD_NOT_FOUND")
    return json.loads(storage.get(meta_key))


def _hamming(a: int, b: int) -> int:
    return ((a ^ b) & 0xFFFF_FFFF_FFFF_FFFF).bit_count()


def possible_duplicates(conn: psycopg.Connection, storage: LocalStorage, user_id: uuid.UUID,
                        dhash: int | None) -> list[ItemSummary]:
    if dhash is None:
        return []
    rows = conn.execute(
        "SELECT id, name, category, subcategory, color_primary, warmth, status, is_virtual, thumb_key, image_hash"
        " FROM clothing_items WHERE user_id = %s AND status <> 'deleted' AND image_hash IS NOT NULL",
        (user_id,)).fetchall()
    close = sorted(((_hamming(dhash, r["image_hash"]), r) for r in rows), key=lambda x: x[0])
    minutes = get_settings().image_url_minutes * 60
    out = []
    for dist, r in close[:3]:
        if dist > DUPLICATE_MAX_DISTANCE:
            break
        thumb = storage.view_url(r["thumb_key"], minutes).url if r["thumb_key"] else ""
        out.append(ItemSummary(id=r["id"], name=r["name"], category=r["category"], subcategory=r["subcategory"],
                               color_primary=r["color_primary"], warmth=r["warmth"], status=r["status"],
                               is_virtual=r["is_virtual"], thumb_url=thumb))
    return out


@router.post("/analyze", response_model=AnalyzeResult, summary="사진 자동 태깅", dependencies=[Depends(same_origin)])
def analyze(body: AnalyzeRequest, user: CurrentUser = Depends(current_user),
            conn: psycopg.Connection = Depends(get_conn),
            tagger: Tagger | FakeTagger = Depends(get_tagger)) -> AnalyzeResult:
    block_demo(user)
    storage = get_storage()
    meta = own_upload(storage, user.id, body.upload_key)
    keys = derived_keys(body.upload_key)
    cache_key = analysis_key(body.upload_key)

    if storage.exists(cache_key):
        cached = json.loads(storage.get(cache_key))
    else:
        usage.check_budget(conn)
        try:
            result = tagger.analyze(storage.get(keys["display"]))
        except TaggingFailed as e:
            for c in e.calls:
                usage.record(conn, user_id=user.id, purpose="tagging", model=c.model, usage=c.usage,
                             total_ms=c.total_ms, error_code=c.error)
            conn.commit()  # 실패한 호출도 기록을 남기고 오류를 돌려준다
            raise ApiError("AI_UNAVAILABLE") from None
        for c in result.calls:
            usage.record(conn, user_id=user.id, purpose="tagging", model=c.model, usage=c.usage,
                         total_ms=c.total_ms, error_code=c.error)
        cached = {"is_clothing": result.is_clothing, "multiple_items": result.multiple_items,
                  "suggestion": result.attributes, "warmth": result.warmth,
                  "confidence": {k: round(v, 3) for k, v in result.confidence.items()},
                  "needs_review": result.needs_review, "model": result.model, "reviewed": result.reviewed}
        storage.put(cache_key, json.dumps(cached, ensure_ascii=False).encode())

    preview = storage.view_url(keys["display"], get_settings().image_url_minutes * 60)
    return AnalyzeResult(
        upload_key=body.upload_key, is_clothing=cached["is_clothing"], multiple_items=cached["multiple_items"],
        suggestion=ItemAttributes(**cached["suggestion"]) if cached["suggestion"] else None,
        warmth=cached["warmth"], confidence=cached["confidence"], needs_review=cached["needs_review"],
        possible_duplicates=possible_duplicates(conn, storage, user.id, meta.get("dhash")),
        preview_url=preview.url)
