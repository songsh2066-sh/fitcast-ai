"""로컬 저장소의 서명 URL 처리 (STORAGE_BACKEND=local일 때만 등록).

- PUT /api/storage/upload: 발급받은 업로드 URL로 사진을 올린다. 서명이 맞으면 로그인 쿠키 없이도 받는다
  (S3의 서명 URL과 같은 방식). 받은 사진은 바로 검사하고 WebP 3종으로 바꾼다.
- GET /api/storage/file: 서명된 보기 URL로 사진을 내려준다.
"""
from fastapi import APIRouter, Query, Request
from fastapi.responses import JSONResponse, Response

from .config import get_settings
from .errors import ApiError
from .images import ImageUnreadable
from .items.uploads import MAX_BYTES, RAW_SUFFIXES, daily_limit_error, prepare_upload
from .storage import get_storage

router = APIRouter(prefix="/api/storage", tags=["저장소 (로컬 개발용)"], include_in_schema=False)

MEDIA = {".webp": "image/webp", ".jpg": "image/jpeg", ".png": "image/png", ".heic": "image/heic"}


@router.put("/upload")
async def upload(request: Request, key: str = Query(max_length=300), exp: int = Query(),
                 ct: str = Query(max_length=100), max: int = Query(gt=0, le=MAX_BYTES),
                 sig: str = Query(max_length=64)) -> JSONResponse:
    storage = get_storage()
    if not storage.verify("PUT", key, exp, sig, ct, str(max)) or not key.startswith("tmp/"):
        raise ApiError("FORBIDDEN", message="업로드 주소가 만료됐거나 올바르지 않아요. 다시 올려 주세요.")
    if request.headers.get("content-type", "").split(";")[0].strip().lower() != ct:
        raise ApiError("UNSUPPORTED_MEDIA_TYPE", {"expected": ct})

    body = bytearray()
    async for chunk in request.stream():  # 선언한 크기를 넘으면 끝까지 받지 않고 끊는다
        body.extend(chunk)
        if len(body) > max:
            raise ApiError("UPLOAD_TOO_LARGE", {"max_bytes": max})
    if not body:
        raise ApiError("IMAGE_UNREADABLE")

    settings = get_settings()
    prefix = key.rsplit("/", 1)[0]
    if not storage.exists(key) and storage.count_prefix(prefix, RAW_SUFFIXES) >= settings.uploads_per_day:
        raise daily_limit_error(settings.uploads_per_day)

    try:
        meta = prepare_upload(storage, key, bytes(body))  # 먼저 변환해 보고, 사진이 아니면 원본도 저장하지 않는다
    except ImageUnreadable:
        raise ApiError("IMAGE_UNREADABLE") from None
    storage.put(key, bytes(body))
    thumb = storage.view_url(meta["keys"]["thumb"], settings.image_url_minutes * 60)
    # S3 서명 URL은 빈 200을 주지만, 로컬에서는 확인하기 쉽게 썸네일 주소를 함께 준다 (화면은 없어도 동작해야 한다)
    return JSONResponse({"upload_key": key, "thumb_url": thumb.url, "width": meta["width"], "height": meta["height"]})


@router.get("/file")
def file(key: str = Query(max_length=300), exp: int = Query(), sig: str = Query(max_length=64)) -> Response:
    storage = get_storage()
    if not storage.verify("GET", key, exp, sig):
        raise ApiError("FORBIDDEN", message="사진 주소가 만료됐거나 올바르지 않아요.")
    if not storage.exists(key):
        raise ApiError("NOT_FOUND")
    suffix = "." + key.rsplit(".", 1)[-1].lower()
    return Response(storage.get(key), media_type=MEDIA.get(suffix, "application/octet-stream"),
                    headers={"Cache-Control": "private, max-age=600", "X-Content-Type-Options": "nosniff"})
