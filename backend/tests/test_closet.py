"""옷장 목록·수정·삭제·복구 (FR-WRD-04·05).
완료 기준: 필터를 조합한 결과가 조건과 일치하고, 삭제한 아이템을 복구할 수 있다."""
import itertools
import uuid

import pytest

from scripts.purge_deleted_items import purge
from tests.conftest import ORIGIN, agree_all, login, sql

SUB = {"outer": ["wool_coat", "padding", "jacket"], "top": ["knit", "shirt", "short_sleeve_tee"],
       "bottom": ["jeans", "slacks", "skirt"], "shoes": ["boots", "sneakers"]}
SEASONS = [["winter"], ["fall", "winter"], ["spring", "fall"], ["summer"]]
COLORS = ["navy", "black", "white", "beige", "gray"]


@pytest.fixture
def me(client):
    login(client, "kakao", user=1)
    agree_all(client)
    return uuid.UUID(client.get("/api/me").json()["id"])


def add(user_id: uuid.UUID, name: str, category: str, subcategory: str, color: str, seasons: list[str],
        thickness: str = "medium", warmth: int = 3, created_offset_min: int = 0, **extra) -> str:
    item_id = str(uuid.uuid4())
    base = f"items/{user_id}/{item_id}"
    cols = {"id": item_id, "user_id": user_id, "name": name, "category": category, "subcategory": subcategory,
            "color_primary": color, "thickness": thickness, "warmth": warmth, "seasons": seasons,
            "original_key": f"{base}/original.webp", "display_key": f"{base}/display.webp",
            "thumb_key": f"{base}/thumb.webp"} | extra
    names = ", ".join(cols) + ", created_at"
    marks = ", ".join(["%s"] * len(cols)) + ", now() - make_interval(mins => %s)"
    sql(f"INSERT INTO clothing_items ({names}) VALUES ({marks})", (*cols.values(), created_offset_min))
    return item_id


@pytest.fixture
def closet(client, me):
    """대분류 4개 × 여러 세부 종류·색·계절 조합 22벌 (최근 등록이 앞)."""
    ids, n = [], 0
    for cat, subs in SUB.items():
        for sub, seasons, color in itertools.islice(zip(itertools.cycle(subs), itertools.cycle(SEASONS),
                                                        itertools.cycle(COLORS)), 6 if cat != "shoes" else 4):
            ids.append(add(me, f"{color} {sub} {n}", cat, sub, color, seasons, created_offset_min=n))
            n += 1
    return client, ids


def items(client, **params):
    r = client.get("/api/items", params=params)
    assert r.status_code == 200, r.text
    return r.json()


@pytest.mark.parametrize("params", [
    {"category": "outer"},
    {"season": ["winter"]},
    {"color": ["navy", "black"]},
    {"category": "top", "season": ["fall"], "color": ["black", "white"]},
    {"category": "bottom", "season": ["summer", "spring"]},
    {"category": "shoes", "color": ["purple"]},  # 결과 없음
])
def test_filters_combined_all_hold(closet, params):
    """완료 기준: 필터를 조합한 결과가 조건을 모두 만족한다 (계절·색은 여러 개면 하나라도)."""
    client, _ = closet
    got = items(client, **params, limit=100)["items"]
    expected = sql("SELECT count(*) FROM clothing_items WHERE (%(c)s::text IS NULL OR category = %(c)s)"
                   " AND (%(s)s::text[] IS NULL OR seasons::text[] && %(s)s::text[])"
                   " AND (%(k)s::text[] IS NULL OR color_primary::text = ANY(%(k)s::text[]))",
                   {"c": params.get("category"), "s": params.get("season"), "k": params.get("color")})[0][0]
    assert len(got) == expected
    for it in got:
        assert "category" not in params or it["category"] == params["category"]
        assert "season" not in params or set(it["seasons"]) & set(params["season"])
        assert "color" not in params or it["color_primary"] in params["color"]


def test_counts_sort_search_and_pages(closet):
    client, ids = closet
    body = items(client, limit=10)
    assert body["counts"] == {"all": 22, "top": 6, "bottom": 6, "outer": 6, "dress": 0, "shoes": 4, "accessory": 0}
    assert [it["id"] for it in body["items"]] == ids[:10]  # 최근 등록순
    seen = [it["id"] for it in body["items"]]
    cursor = body["next_cursor"]
    while cursor:
        page = items(client, limit=10, cursor=cursor)
        seen += [it["id"] for it in page["items"]]
        cursor = page["next_cursor"]
    assert seen == ids and len(set(seen)) == 22
    assert [it["name"] for it in items(client, q="padding")["items"]] and \
        all("padding" in it["name"] for it in items(client, q="padding")["items"])
    assert items(client, q="100%")["items"] == []  # % 는 글자 그대로 찾는다
    r = client.get("/api/items", params={"cursor": "not-a-cursor"})
    assert r.status_code == 422 and r.json()["code"] == "VALIDATION_FAILED"


def test_only_my_items_and_not_virtual(client, me):
    add(me, "내 코트", "outer", "wool_coat", "navy", ["winter"])
    add(me, "가상 코트", "outer", "wool_coat", "navy", ["winter"], is_virtual=True,
        virtual_expires_at="2099-01-01", product_url="https://shop.example.com/coat")
    client.post("/api/auth/logout", headers=ORIGIN)
    login(client, "kakao", user=2)
    agree_all(client)
    assert items(client)["items"] == [] and items(client)["counts"]["all"] == 0
    client.post("/api/auth/logout", headers=ORIGIN)
    login(client, "kakao", user=1)
    assert [it["name"] for it in items(client)["items"]] == ["내 코트"]
    assert len(items(client, include_virtual=True)["items"]) == 2


def test_update_partial_and_warmth_rules(client, me):
    item = add(me, "코트", "outer", "wool_coat", "navy", ["winter"], thickness="medium", warmth=4)
    patch = lambda b: client.patch(f"/api/items/{item}", json=b, headers=ORIGIN)  # noqa: E731
    r = patch({"thickness": "thick", "name": "  네이비 롱코트 "})
    assert r.status_code == 200 and r.json()["warmth"] == 5 and r.json()["name"] == "네이비 롱코트"
    assert r.json()["seasons"] == ["winter"]  # 보내지 않은 필드는 그대로
    r = patch({"warmth": 2})
    assert r.json()["warmth"] == 2 and r.json()["warmth_is_manual"] is True
    assert patch({"thickness": "thin"}).json()["warmth"] == 2  # 직접 지정값은 다시 계산하지 않는다
    r = patch({"warmth": None})
    assert r.json()["warmth"] == 3 and r.json()["warmth_is_manual"] is False  # 울 코트 4 + 얇음 -1
    assert patch({"category": "top"}).json()["code"] == "VALIDATION_FAILED"  # 울 코트는 아우터
    r = patch({"category": "top", "subcategory": "knit"})
    assert r.json()["category"] == "top" and r.json()["subcategory_name"] == "니트"
    assert patch({"color_secondary": "navy"}).json()["color_secondary"] is None  # 주 색과 같으면 비움
    assert patch({"name": None}).status_code == 422
    assert patch({"status": "laundry"}).json()["status"] == "laundry"
    assert client.patch(f"/api/items/{item}", json={"name": "x"}).status_code == 403  # Origin 없음


def test_delete_hides_and_restore_brings_back(client, me):
    """완료 기준: 삭제한 아이템을 복구할 수 있다."""
    keep = add(me, "니트", "top", "knit", "gray", ["winter"])
    gone = add(me, "패딩", "outer", "padding", "black", ["winter"])
    assert client.delete(f"/api/items/{gone}", headers=ORIGIN).status_code == 204
    assert client.delete(f"/api/items/{gone}", headers=ORIGIN).status_code == 204  # 다시 보내도 같다
    assert [it["id"] for it in items(client)["items"]] == [keep]
    assert items(client)["counts"]["outer"] == 0
    deleted = items(client, status="deleted")["items"]
    assert [it["id"] for it in deleted] == [gone] and deleted[0]["restorable_until"]
    assert client.patch(f"/api/items/{gone}", json={"name": "x"}, headers=ORIGIN).status_code == 404
    r = client.post(f"/api/items/{gone}/restore", headers=ORIGIN)
    assert r.status_code == 200 and r.json()["status"] == "active" and r.json()["deleted_at"] is None
    assert {it["id"] for it in items(client)["items"]} == {keep, gone}


def test_after_30_days_deleted_item_is_gone(client, me):
    old = add(me, "오래된 셔츠", "top", "shirt", "white", ["spring"])
    client.delete(f"/api/items/{old}", headers=ORIGIN)
    sql("UPDATE clothing_items SET deleted_at = now() - interval '31 days' WHERE id = %s", (old,))
    assert items(client, status="deleted")["items"] == []
    assert client.get(f"/api/items/{old}").status_code == 404
    assert client.post(f"/api/items/{old}/restore", headers=ORIGIN).json()["code"] == "NOT_FOUND"
    assert purge() == 1 and sql("SELECT count(*) FROM clothing_items WHERE id = %s", (old,))[0][0] == 0


def test_other_users_item_is_not_found(client, me):
    item = add(me, "코트", "outer", "wool_coat", "navy", ["winter"])
    client.post("/api/auth/logout", headers=ORIGIN)
    login(client, "kakao", user=2)
    agree_all(client)
    assert client.get(f"/api/items/{item}").status_code == 404
    assert client.patch(f"/api/items/{item}", json={"name": "x"}, headers=ORIGIN).status_code == 404
    assert client.delete(f"/api/items/{item}", headers=ORIGIN).status_code == 404
    assert client.post(f"/api/items/{item}/restore", headers=ORIGIN).status_code == 404
