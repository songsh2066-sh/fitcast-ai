"""아이템 저장과 조회 (FR-WRD-03, SCR-211 → 옷장).

POST /api/items
- 분석 결과를 사용자가 확인·수정한 값으로 옷장에 저장한다. 대분류와 세부 종류는 짝이 맞아야 한다.
- id는 클라이언트가 만든다. 같은 id와 upload_key로 다시 보내면 200과 기존 아이템을 돌려줘 두 번 저장되지 않는다.
  같은 id가 다른 업로드나 다른 사용자에게 쓰였으면 409 ID_CONFLICT.
- 사진은 tmp/ 업로드에서 items/{user_id}/{item_id}/ 로 옮긴다(24시간 정리 대상에서 빠진다).
  받은 원본 파일은 내용을 비우고 이름만 남겨, EXIF가 든 원본을 지우면서도 하루 업로드 수 계산은 유지한다.
- 등록 기록(items/.../meta.json)에 업로드 키, AI 신뢰도, 사용자가 고친 속성(edited_fields)을 남긴다.
  '자동 태깅 수정률'(PRD 지표, 목표 20% 이하)은 이 기록으로 계산한다 (scripts/tagging_edit_rate.py).

GET /api/items/{item_id}: 내 아이템 상세. 남의 것이거나 없으면 404 NOT_FOUND.
"""
import json
import uuid
from datetime import UTC, datetime, timedelta

import psycopg
from fastapi import APIRouter, Depends, Response

from contract.schemas import ImageUrls, Item, ItemAttributes, ItemCreate

from ..auth.deps import block_demo, current_user, same_origin
from ..auth.sessions import CurrentUser
from ..config import get_settings
from ..db import get_conn
from ..errors import ApiError
from ..storage import LocalStorage, get_storage
from .analyze import analysis_key, own_upload
from .tagging import SUBCATEGORIES, warmth_of
from .uploads import derived_keys

router = APIRouter(prefix="/api/items", tags=["옷장"])

EDITABLE_FIELDS = set(ItemAttributes.model_fields) | {"warmth"}
RESTORE_DAYS = 30

ITEM_SQL = """
SELECT ci.*, cs.name_ko AS subcategory_name, coalesce(s.wear_count, 0) AS wear_count, s.last_worn_date
FROM clothing_items ci
JOIN clothing_subcategories cs ON cs.code = ci.subcategory AND cs.category = ci.category
LEFT JOIN item_wear_stats s ON s.item_id = ci.id
WHERE ci.id = %s
"""


def item_keys(user_id: uuid.UUID, item_id: uuid.UUID) -> dict[str, str]:
    base = f"items/{user_id}/{item_id}"
    return {name: f"{base}/{name}.webp" for name in ("original", "display", "thumb")} | {"meta": f"{base}/meta.json"}


def _validation(loc: str, message: str) -> ApiError:
    return ApiError("VALIDATION_FAILED", {"fields": [{"loc": ["body", loc], "message": message}]})


def _as_list(value) -> list[str]:
    """도메인 배열(season_list 등)이 문자열로 올 때도 목록으로 돌려준다."""
    if isinstance(value, list):
        return value
    return [v for v in str(value).strip("{}").split(",") if v]


def to_item(row: dict, storage: LocalStorage) -> Item:
    settings = get_settings()
    if row["thumb_key"]:
        thumb = storage.view_url(row["thumb_key"], settings.image_url_minutes * 60)
        display = storage.view_url(row["display_key"], settings.image_url_minutes * 60)
        image = ImageUrls(thumb_url=thumb.url, display_url=display.url, expires_at=thumb.expires_at)
    else:  # 가상 아이템(v2)은 상품 이미지 URL을 그대로 쓴다
        image = ImageUrls(thumb_url=row["external_image_url"], display_url=row["external_image_url"])
    deleted_at = row["deleted_at"]
    return Item(
        id=row["id"], name=row["name"], category=row["category"], subcategory=row["subcategory"],
        subcategory_name=row["subcategory_name"], color_primary=row["color_primary"],
        color_secondary=row["color_secondary"], thickness=row["thickness"], seasons=_as_list(row["seasons"]),
        styles=_as_list(row["styles"]), material=row["material"], waterproof=row["waterproof"],
        windproof=row["windproof"], warmth=row["warmth"], warmth_is_manual=row["warmth_is_manual"], image=image,
        bg_removed=row["bg_removed"], status=row["status"], deleted_at=deleted_at,
        restorable_until=deleted_at + timedelta(days=RESTORE_DAYS) if deleted_at else None,
        is_virtual=row["is_virtual"], virtual_expires_at=row["virtual_expires_at"],
        product={"url": row["product_url"], "price": row["product_price"]} if row["product_url"] else None,
        wear_count=row["wear_count"], last_worn_date=row["last_worn_date"], created_at=row["created_at"],
        updated_at=row["updated_at"])


def load_item(conn: psycopg.Connection, item_id: uuid.UUID) -> dict | None:
    return conn.execute(ITEM_SQL, (item_id,)).fetchone()


def _replay(conn: psycopg.Connection, storage: LocalStorage, user: CurrentUser, body: ItemCreate,
            response: Response) -> Item:
    """같은 id로 다시 온 요청: 같은 사람·같은 업로드면 기존 아이템(200), 아니면 409."""
    row = load_item(conn, body.id)
    if row is None or row["user_id"] != user.id:
        raise ApiError("ID_CONFLICT")
    meta_key = item_keys(user.id, body.id)["meta"]
    saved_from = json.loads(storage.get(meta_key)).get("upload_key") if storage.exists(meta_key) else None
    if saved_from != body.upload_key:
        raise ApiError("ID_CONFLICT")
    response.status_code = 200
    return to_item(row, storage)


@router.post("", status_code=201, response_model=Item, summary="아이템 저장", dependencies=[Depends(same_origin)])
def create_item(body: ItemCreate, response: Response, user: CurrentUser = Depends(current_user),
                conn: psycopg.Connection = Depends(get_conn)) -> Item:
    block_demo(user)
    if SUBCATEGORIES[body.subcategory.value][0] != body.category.value:
        raise _validation("subcategory", f"{body.subcategory.value}는 {body.category.value}의 세부 종류가 아닙니다")
    unknown = sorted(set(body.edited_fields) - EDITABLE_FIELDS)
    if unknown:
        raise _validation("edited_fields", f"알 수 없는 속성: {', '.join(unknown)}")

    storage = get_storage()
    if conn.execute("SELECT 1 FROM clothing_items WHERE id = %s", (body.id,)).fetchone():
        return _replay(conn, storage, user, body, response)

    meta = own_upload(storage, user.id, body.upload_key)  # 없거나 남의 업로드면 404 UPLOAD_NOT_FOUND
    src, dst = derived_keys(body.upload_key), item_keys(user.id, body.id)
    for name in ("original", "display", "thumb"):
        storage.put(dst[name], storage.get(src[name]))
    record = {"upload_key": body.upload_key, "ai_confidence": body.ai_confidence,
              "edited_fields": sorted(set(body.edited_fields)), "saved_at": datetime.now(UTC).isoformat()}
    storage.put(dst["meta"], json.dumps(record, ensure_ascii=False).encode())

    manual = body.warmth is not None
    warmth = body.warmth if manual else warmth_of(body.subcategory.value, body.thickness.value)
    secondary = body.color_secondary.value if body.color_secondary and body.color_secondary != body.color_primary \
        else None
    try:
        conn.execute(
            "INSERT INTO clothing_items (id, user_id, name, category, subcategory, color_primary, color_secondary,"
            " thickness, warmth, warmth_is_manual, seasons, styles, material, waterproof, windproof,"
            " original_key, display_key, thumb_key, image_hash, ai_confidence)"
            " VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
            (body.id, user.id, body.name.strip(), body.category.value, body.subcategory.value,
             body.color_primary.value, secondary, body.thickness.value, warmth, manual,
             [s.value for s in body.seasons], [s.value for s in body.styles],
             body.material.strip() if body.material and body.material.strip() else None,
             body.waterproof, body.windproof, dst["original"], dst["display"], dst["thumb"], meta.get("dhash"),
             json.dumps(body.ai_confidence) if body.ai_confidence else None))
    except psycopg.errors.UniqueViolation:  # 같은 id가 동시에 두 번 왔다
        conn.rollback()
        return _replay(conn, storage, user, body, response)
    row = load_item(conn, body.id)
    conn.commit()

    # 임시 업로드 정리: 변환본·분석 결과는 지우고, 받은 원본은 내용만 비운다 (하루 한도 계산용으로 이름은 남김)
    for key in (src["original"], src["display"], src["thumb"], src["meta"], analysis_key(body.upload_key)):
        storage.delete(key)
    storage.put(body.upload_key, b"")
    return to_item(row, storage)


@router.get("/{item_id}", response_model=Item, summary="아이템 상세")
def get_item(item_id: uuid.UUID, user: CurrentUser = Depends(current_user),
             conn: psycopg.Connection = Depends(get_conn)) -> Item:
    row = load_item(conn, item_id)
    if row is None or row["user_id"] != user.id:
        raise ApiError("NOT_FOUND")
    return to_item(row, get_storage())
