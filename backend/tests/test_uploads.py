"""사진 업로드 흐름 (FR-WRD-01). 완료 기준: 사진 10장을 올리면 원본과 썸네일이 저장된다."""
import io
import os
import time
import uuid
from urllib.parse import parse_qs, urlsplit

import pytest
from PIL import Image

from app.config import get_settings
from app.items.uploads import derived_keys, today_prefix
from app.storage import get_storage
from tests.conftest import ORIGIN, agree_all, login, sql
from tests.test_images import make_jpeg


@pytest.fixture
def user(client):
    login(client, "kakao")
    agree_all(client)
    return client


def tickets(client, files):
    return client.post("/api/items/uploads", json={"files": files}, headers=ORIGIN)


def put(client, ticket, data: bytes, content_type: str | None = None):
    return client.put(ticket["upload_url"], content=data,
                      headers={"Content-Type": content_type or ticket["headers"]["Content-Type"]})


def test_ten_photos_store_original_and_thumbnail(user):
    """완료 기준: 사진 10장을 올리면 원본과 썸네일이 저장된다."""
    photos = [make_jpeg(1600 + i * 50, 1200, orientation=6 if i % 2 else None, gps=True) for i in range(10)]
    r = tickets(user, [{"content_type": "image/jpeg", "size_bytes": len(p)} for p in photos])
    assert r.status_code == 201, r.text
    ups = r.json()["uploads"]
    assert len(ups) == 10 and len({u["upload_key"] for u in ups}) == 10
    me = user.get("/api/me").json()["id"]
    storage = get_storage()
    for u, p in zip(ups, photos, strict=True):
        assert u["upload_key"].startswith(f"tmp/{me}/") and u["method"] == "PUT"
        res = put(user, u, p)
        assert res.status_code == 200, res.text
        keys = derived_keys(u["upload_key"])
        assert storage.exists(u["upload_key"])  # 받은 파일
        for name in ("original", "display", "thumb"):
            assert storage.exists(keys[name])
        thumb = Image.open(io.BytesIO(storage.get(keys["thumb"])))
        assert thumb.format == "WEBP" and max(thumb.size) == 320 and len(thumb.getexif()) == 0
        # 썸네일 서명 URL로 내려받을 수 있다
        img = user.get(res.json()["thumb_url"])
        assert img.status_code == 200 and img.headers["content-type"] == "image/webp"


def test_requires_login_consent_and_origin(client):
    body = {"files": [{"content_type": "image/jpeg", "size_bytes": 100}]}
    assert client.post("/api/items/uploads", json=body, headers=ORIGIN).status_code == 401
    login(client, "kakao")
    r = client.post("/api/items/uploads", json=body, headers=ORIGIN)
    assert r.status_code == 403 and r.json()["code"] == "CONSENT_REQUIRED"
    agree_all(client)
    assert client.post("/api/items/uploads", json=body).status_code == 403  # Origin 없음
    assert client.post("/api/items/uploads", json=body, headers=ORIGIN).status_code == 201


def test_demo_user_blocked(client):
    login(client, "kakao")
    sql("UPDATE users SET auth_provider = 'demo', provider_user_id = NULL, demo_expires_at = now() + interval '1 day'")
    r = tickets(client, [{"content_type": "image/jpeg", "size_bytes": 100}])
    assert r.status_code == 403 and r.json()["code"] == "DEMO_NOT_ALLOWED"


@pytest.mark.parametrize("files, status, code", [
    ([{"content_type": "image/gif", "size_bytes": 100}], 415, "UNSUPPORTED_MEDIA_TYPE"),
    ([{"content_type": "image/jpeg", "size_bytes": 10 * 1024 * 1024 + 1}], 413, "UPLOAD_TOO_LARGE"),
    ([{"content_type": "image/jpeg", "size_bytes": 100}] * 11, 422, "VALIDATION_FAILED"),
    ([], 422, "VALIDATION_FAILED"),
])
def test_ticket_validation(user, files, status, code):
    r = tickets(user, files)
    assert r.status_code == status and r.json()["code"] == code


def test_put_checks_signature_type_size_and_content(user):
    good = make_jpeg(800, 600)
    t = tickets(user, [{"content_type": "image/jpeg", "size_bytes": len(good)}]).json()["uploads"][0]

    # 서명을 바꾸거나 키를 바꾸면 거부
    q = parse_qs(urlsplit(t["upload_url"]).query)
    forged = t["upload_url"].replace(q["sig"][0], "0" * 64)
    assert put(user, {**t, "upload_url": forged}, good).status_code == 403
    other = t["upload_url"].replace(q["key"][0].split("/")[1], "00000000-0000-0000-0000-000000000000")
    assert put(user, {**t, "upload_url": other}, good).status_code == 403

    assert put(user, t, good, "image/png").status_code == 415           # 선언과 다른 형식
    assert put(user, t, good + b"0" * 10).status_code == 413            # 선언보다 큰 파일
    r = put(user, t, b"x" * 100)                                         # 사진이 아님
    assert r.status_code == 422 and r.json()["code"] == "IMAGE_UNREADABLE"
    assert not get_storage().exists(t["upload_key"])                     # 거부한 파일은 남기지 않음
    assert put(user, t, good).status_code == 200
    assert put(user, t, good).status_code == 200                         # 재시도해도 같은 결과


def test_expired_upload_url(user):
    s = get_storage()
    uid = uuid.UUID(user.get("/api/me").json()["id"])
    key = f"{today_prefix(uid)}/x.jpg"
    expired = s.upload_url(key, "image/jpeg", 1000, -1)
    r = user.put(expired.url, content=b"abc", headers={"Content-Type": "image/jpeg"})
    assert r.status_code == 403


def test_view_url_signature(user):
    good = make_jpeg(400, 300)
    t = tickets(user, [{"content_type": "image/jpeg", "size_bytes": len(good)}]).json()["uploads"][0]
    thumb_url = put(user, t, good).json()["thumb_url"]
    q = parse_qs(urlsplit(thumb_url).query)
    assert user.get(thumb_url.replace(q["sig"][0], "f" * 64)).status_code == 403
    assert user.get(thumb_url.replace("thumb.webp", "original.webp")).status_code == 403  # 서명은 키마다 다름


def test_daily_limit(user, monkeypatch):
    monkeypatch.setattr(get_settings(), "uploads_per_day", 3)
    photo = make_jpeg(300, 200)
    ts = tickets(user, [{"content_type": "image/jpeg", "size_bytes": len(photo)}] * 3).json()["uploads"]
    for t in ts:
        assert put(user, t, photo).status_code == 200
    r = tickets(user, [{"content_type": "image/jpeg", "size_bytes": len(photo)}])
    assert r.status_code == 429 and r.json()["code"] == "DAILY_LIMIT_REACHED"
    assert r.json()["details"]["limit"] == 3


def test_cleanup_old_uploads(user):
    photo = make_jpeg(300, 200)
    t = tickets(user, [{"content_type": "image/jpeg", "size_bytes": len(photo)}]).json()["uploads"][0]
    put(user, t, photo)
    s = get_storage()
    old = time.time() - 25 * 3600
    for k in [t["upload_key"], *derived_keys(t["upload_key"]).values()]:
        os.utime(s._path(k), (old, old))
    assert s.purge_tmp_older_than(24 * 3600) == 5  # 원본 + WebP 3종 + 메타
    assert not s.exists(t["upload_key"])
