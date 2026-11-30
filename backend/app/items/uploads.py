"""사진 업로드 (FR-WRD-01).

1. POST /api/items/uploads: 사진마다 업로드 키와 15분짜리 서명 URL을 발급한다.
2. 브라우저가 그 URL로 파일을 PUT 한다 (app/storage_routes.py).
3. 서버가 사진을 검사하고 WebP 원본·화면용·썸네일을 만든다 (prepare_upload).
4. 7일차 분석과 8일차 저장은 이 업로드 키를 쓴다. 저장하지 않은 업로드는 24시간 뒤 지운다.
"""
import json
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field

from contract.schemas import UploadTickets

from ..auth.deps import block_demo, current_user, same_origin
from ..auth.sessions import CurrentUser
from ..config import get_settings
from ..errors import ApiError
from ..images import process
from ..storage import LocalStorage, get_storage

router = APIRouter(prefix="/api/items", tags=["옷장"])

EXT = {"image/jpeg": "jpg", "image/png": "png", "image/heic": "heic", "image/webp": "webp"}
RAW_SUFFIXES = tuple("." + e for e in EXT.values())
MAX_BYTES = 10 * 1024 * 1024
KST = timezone(timedelta(hours=9))


class UploadFileIn(BaseModel):
    """계약(UploadFile)과 같은 필드. 형식·크기 오류를 415·413으로 알려 주려고 여기서는 느슨하게 받는다."""
    model_config = ConfigDict(extra="forbid")
    content_type: str = Field(max_length=100)
    size_bytes: int = Field(gt=0)


class UploadRequestIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    files: list[UploadFileIn] = Field(min_length=1, max_length=10)


def today_prefix(user_id: uuid.UUID, now: datetime | None = None) -> str:
    day = (now or datetime.now(KST)).astimezone(KST).strftime("%Y%m%d")
    return f"tmp/{user_id}/{day}"


def uploads_today(storage: LocalStorage, user_id: uuid.UUID) -> int:
    return storage.count_prefix(today_prefix(user_id), RAW_SUFFIXES)


def daily_limit_error(limit: int) -> ApiError:
    tomorrow = (datetime.now(KST) + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    return ApiError("DAILY_LIMIT_REACHED", {"limit": limit, "resets_at": tomorrow.isoformat()})


def derived_keys(upload_key: str) -> dict[str, str]:
    base = upload_key.rsplit(".", 1)[0]
    return {name: f"{base}/{name}.webp" for name in ("original", "display", "thumb")} | {"meta": f"{base}/meta.json"}


def prepare_upload(storage: LocalStorage, upload_key: str, data: bytes | None = None) -> dict:
    """업로드한 사진을 WebP 3종으로 바꿔 저장하고 메타데이터를 돌려준다. 이미 했으면 그대로 돌려준다 (재시도 안전)."""
    keys = derived_keys(upload_key)
    if storage.exists(keys["meta"]):
        return json.loads(storage.get(keys["meta"]))
    result = process(data if data is not None else storage.get(upload_key))  # ImageUnreadable은 호출한 쪽이 처리
    for name in ("original", "display", "thumb"):
        storage.put(keys[name], result.files[name])
    meta = {"keys": {k: v for k, v in keys.items() if k != "meta"}, "width": result.width, "height": result.height,
            "dhash": result.dhash, "bytes": {k: len(v) for k, v in result.files.items()}}
    storage.put(keys["meta"], json.dumps(meta).encode())
    return meta


@router.post("/uploads", status_code=201, response_model=UploadTickets, summary="사진 업로드 URL 발급",
             dependencies=[Depends(same_origin)])
def create_uploads(body: UploadRequestIn, user: CurrentUser = Depends(current_user)) -> UploadTickets:
    block_demo(user)
    settings = get_settings()
    for i, f in enumerate(body.files):
        if f.content_type not in EXT:
            raise ApiError("UNSUPPORTED_MEDIA_TYPE", {"index": i, "content_type": f.content_type})
        if f.size_bytes > MAX_BYTES:
            raise ApiError("UPLOAD_TOO_LARGE", {"index": i, "max_bytes": MAX_BYTES})
    storage = get_storage()
    if uploads_today(storage, user.id) + len(body.files) > settings.uploads_per_day:
        raise daily_limit_error(settings.uploads_per_day)

    prefix = today_prefix(user.id)
    tickets = []
    for f in body.files:
        key = f"{prefix}/{uuid.uuid4()}.{EXT[f.content_type]}"
        signed = storage.upload_url(key, f.content_type, f.size_bytes, settings.upload_url_minutes * 60)
        tickets.append({"upload_key": key, "upload_url": signed.url, "method": "PUT",
                        "headers": {"Content-Type": f.content_type}, "expires_at": signed.expires_at})
    return UploadTickets(uploads=tickets)
