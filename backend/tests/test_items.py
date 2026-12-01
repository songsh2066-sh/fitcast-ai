"""아이템 저장 (FR-WRD-03). 완료 기준: 사진 한 장을 올려 속성을 확인하고 저장할 수 있다."""
import json
import uuid

import pytest

from app.items.routes import item_keys
from app.items.uploads import derived_keys
from app.storage import get_storage
from tests.conftest import ORIGIN, agree_all, login, sql
from tests.test_tagging import analyze, uploaded_key


@pytest.fixture
def user(client):
    login(client, "kakao")
    agree_all(client)
    return client


def body(upload_key: str, item_id: str | None = None, **over) -> dict:
    b = {"id": item_id or str(uuid.uuid4()), "upload_key": upload_key, "name": "네이비 울 코트", "category": "outer",
         "subcategory": "wool_coat", "color_primary": "navy", "color_secondary": None, "thickness": "thick",
         "seasons": ["winter"], "styles": ["minimal"], "material": "울", "waterproof": False, "windproof": False,
         "ai_confidence": {"category": 0.98, "thickness": 0.64}, "edited_fields": ["material"]}
    b.update(over)
    return b


def save(client, b: dict, headers=ORIGIN):
    return client.post("/api/items", json=b, headers=headers)


def test_save_after_analysis_moves_photo_and_returns_item(user):
    """완료 기준: 사진을 올려 분석 결과를 확인하고 저장한다."""
    key = uploaded_key(user)
    assert analyze(user, key).status_code == 200  # 키가 없으면 가짜 태깅 (CI)
    me = user.get("/api/me").json()["id"]
    b = body(key)
    r = save(user, b)
    assert r.status_code == 201, r.text
    item = r.json()
    assert item["id"] == b["id"] and item["subcategory_name"] == "울 코트"
    assert item["warmth"] == 5 and item["warmth_is_manual"] is False  # 울 코트 4 + 두꺼움 1
    assert item["status"] == "active" and item["wear_count"] == 0 and item["is_virtual"] is False
    assert user.get(item["image"]["thumb_url"]).headers["content-type"] == "image/webp"

    storage = get_storage()
    keys = item_keys(uuid.UUID(me), uuid.UUID(b["id"]))
    assert all(storage.exists(keys[k]) for k in ("original", "display", "thumb", "meta"))
    record = json.loads(storage.get(keys["meta"]))
    assert record["upload_key"] == key and record["edited_fields"] == ["material"]
    # 임시 변환본은 지우고, 받은 원본은 내용만 비운다 (EXIF가 든 원본 제거, 하루 한도 계산은 유지)
    src = derived_keys(key)
    assert not storage.exists(src["display"]) and not storage.exists(src["meta"])
    assert storage.exists(key) and storage.get(key) == b""
    # 저장한 사진은 다시 분석할 수 없다
    assert analyze(user, key).json()["code"] == "UPLOAD_NOT_FOUND"

    got = user.get(f"/api/items/{b['id']}")
    assert got.status_code == 200 and got.json()["name"] == "네이비 울 코트"
    row = sql("SELECT image_hash IS NOT NULL, ai_confidence FROM clothing_items WHERE id = %s", (b["id"],))[0]
    assert row[0] and row[1] == {"category": 0.98, "thickness": 0.64}


def test_retry_with_same_id_returns_existing_item(user):
    key = uploaded_key(user)
    b = body(key)
    first = save(user, b)
    again = save(user, b)
    assert first.status_code == 201 and again.status_code == 200
    assert again.json()["id"] == first.json()["id"]
    assert sql("SELECT count(*) FROM clothing_items")[0][0] == 1


def test_same_id_for_another_upload_or_user_conflicts(client):
    login(client, "kakao", user=1)
    agree_all(client)
    b = body(uploaded_key(client))
    assert save(client, b).status_code == 201
    other_upload = body(uploaded_key(client), item_id=b["id"])
    r = save(client, other_upload)
    assert r.status_code == 409 and r.json()["code"] == "ID_CONFLICT"

    client.post("/api/auth/logout", headers=ORIGIN)
    login(client, "kakao", user=2)
    agree_all(client)
    r = save(client, body(uploaded_key(client), item_id=b["id"]))
    assert r.status_code == 409 and r.json()["code"] == "ID_CONFLICT"


def test_only_own_finished_upload(client):
    login(client, "kakao", user=1)
    agree_all(client)
    key = uploaded_key(client)
    assert save(client, body("tmp/not-a-key.jpg")).json()["code"] == "UPLOAD_NOT_FOUND"
    client.post("/api/auth/logout", headers=ORIGIN)
    login(client, "kakao", user=2)
    agree_all(client)
    r = save(client, body(key))
    assert r.status_code == 404 and r.json()["code"] == "UPLOAD_NOT_FOUND"
    assert sql("SELECT count(*) FROM clothing_items")[0][0] == 0


@pytest.mark.parametrize("over, loc", [
    ({"category": "top"}, "subcategory"),            # 울 코트는 아우터
    ({"edited_fields": ["price"]}, "edited_fields"),
    ({"category": None}, "category"),                 # 대분류 없이는 저장할 수 없다 (FR-WRD-03)
    ({"seasons": []}, "seasons"),
    ({"name": ""}, "name"),
])
def test_invalid_values_are_rejected(user, over, loc):
    r = save(user, body(uploaded_key(user), **over))
    assert r.status_code == 422 and r.json()["code"] == "VALIDATION_FAILED"
    assert any(f["loc"][-1] == loc or loc in f["loc"] for f in r.json()["details"]["fields"])


def test_manual_warmth_and_secondary_color(user):
    r = save(user, body(uploaded_key(user), warmth=3, color_secondary="navy", material="  ", edited_fields=[]))
    item = r.json()
    assert r.status_code == 201 and item["warmth"] == 3 and item["warmth_is_manual"] is True
    assert item["color_secondary"] is None and item["material"] is None  # 주 색과 같으면 비운다


def test_save_without_analysis_direct_input(user):
    """'옷을 찾지 못했어요' → 직접 입력해서 저장할 수 있다 (분석 결과 없이)."""
    r = save(user, body(uploaded_key(user), ai_confidence=None, edited_fields=[]))
    assert r.status_code == 201


def test_get_item_is_owner_only(client):
    login(client, "kakao", user=1)
    agree_all(client)
    b = body(uploaded_key(client))
    save(client, b)
    client.post("/api/auth/logout", headers=ORIGIN)
    login(client, "kakao", user=2)
    agree_all(client)
    assert client.get(f"/api/items/{b['id']}").json()["code"] == "NOT_FOUND"
    assert client.get(f"/api/items/{uuid.uuid4()}").status_code == 404


def test_edit_rate_counts_only_analyzed_items(user):
    from pathlib import Path

    from app.config import get_settings
    from scripts.tagging_edit_rate import TRACKED, edit_rate
    save(user, body(uploaded_key(user), edited_fields=["material", "thickness", "warmth"]))
    save(user, body(uploaded_key(user), edited_fields=[]))
    save(user, body(uploaded_key(user), ai_confidence=None, edited_fields=["name"]))  # 직접 입력: 제외
    r = edit_rate(Path(get_settings().storage_dir))
    assert r["items"] >= 2 and r["edited"] >= 2  # 다른 테스트가 같은 저장소에 남긴 기록이 있을 수 있다
    assert r["total"] == r["items"] * len(TRACKED) and "warmth" not in r["by_field"]


def test_requires_origin_and_login(client):
    assert save(client, body("tmp/x.jpg")).status_code == 401
    login(client, "kakao")
    agree_all(client)
    assert save(client, body(uploaded_key(client)), headers={}).status_code == 403
