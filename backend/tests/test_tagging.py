"""사진 자동 태깅 (FR-WRD-02). 모델 호출은 가짜 응답(httpx.MockTransport)으로 대신한다 (비용 0, 네트워크 없음)."""
import json

import httpx
import pytest

from app.ai.client import AnthropicClient
from app.ai.pricing import cost_usd
from app.config import Settings
from app.items import analyze as analyze_mod
from app.items.tagging import (
    CATEGORIES,
    COLORS,
    SEASONS,
    STYLES,
    SUBCATEGORIES,
    THICKNESS,
    Tagger,
    TaggingFailed,
    normalize,
    warmth_of,
)
from contract import enums
from tests.conftest import ORIGIN, agree_all, login, sql
from tests.test_images import make_jpeg
from tests.test_uploads import put, tickets

CONF_HIGH = {"is_clothing": 0.99, "category": 0.97, "subcategory": 0.92, "color_primary": 0.9, "thickness": 0.62,
             "seasons": 0.8, "material": 0.55}


def tool_input(**over):
    base = {"is_clothing": True, "multiple_items": False, "name": "네이비 울 코트", "category": "outer",
            "subcategory": "wool_coat", "color_primary": "navy", "color_secondary": None, "thickness": "thick",
            "seasons": ["winter"], "styles": ["minimal", "classic"], "material": "울", "waterproof": False,
            "windproof": False, "confidence": dict(CONF_HIGH)}
    base.update(over)
    return base


class FakeApi:
    """모델별로 정해 둔 답을 돌려주는 가짜 Anthropic API. 받은 요청을 기록한다."""

    def __init__(self, answers: dict[str, dict | int]):
        self.answers = answers
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        body = json.loads(request.content)
        answer = self.answers[body["model"]]
        if isinstance(answer, int):
            return httpx.Response(answer, json={"type": "error", "error": {"type": "api_error", "message": "x"}})
        return httpx.Response(200, json={
            "id": "msg_test", "type": "message", "role": "assistant", "model": body["model"],
            "content": [{"type": "thinking", "thinking": "", "signature": "x"},
                        {"type": "text", "text": json.dumps(answer, ensure_ascii=False)}],
            "stop_reason": "end_turn", "usage": {"input_tokens": 1500, "output_tokens": 250}})

    def models(self) -> list[str]:
        return [json.loads(r.content)["model"] for r in self.requests]


def make_tagger(api: FakeApi, threshold: float = 0.7) -> Tagger:
    settings = Settings(_env_file=None, anthropic_api_key="sk-ant-test", anthropic_workspace_id="wrkspc_test")
    client = AnthropicClient(settings, transport=httpx.MockTransport(api))
    return Tagger(client, model="claude-haiku-5-5", review_model="claude-sonnet-5-5", threshold=threshold)


# --- 값 목록·보온 지수 -----------------------------------------------------------
def test_value_lists_match_contract():
    assert set(CATEGORIES) == {e.value for e in enums.Category}
    assert set(SUBCATEGORIES) == {e.value for e in enums.Subcategory}
    assert set(COLORS) == {e.value for e in enums.Color}
    assert set(THICKNESS) == {e.value for e in enums.Thickness}
    assert set(SEASONS) == {e.value for e in enums.Season}
    assert set(STYLES) == {e.value for e in enums.Style}


def test_subcategories_match_db(need_db):
    rows = sql("SELECT code, category::text, name_ko, base_warmth FROM clothing_subcategories")
    assert {r[0]: (r[1], r[2], r[3]) for r in rows} == SUBCATEGORIES


def test_warmth_is_base_plus_thickness_clamped():
    assert warmth_of("padding", "thick") == 5      # 5+1 → 5
    assert warmth_of("wool_coat", "thick") == 5    # 4+1
    assert warmth_of("knit", "thin") == 2          # 3-1
    assert warmth_of("skirt", "thin") == 1         # 1-1 → 1


# --- 모델 답 다듬기 ---------------------------------------------------------------
def test_normalize_fixes_values_outside_lists():
    is_clothing, multiple, attrs, conf = normalize(tool_input(
        category="top", subcategory="jeans", color_primary="burgundy", color_secondary="burgundy",
        seasons=[], styles=["casual", "punk", "street", "formal", "sporty"], name="  아주   " + "긴" * 40,
        material="  "))
    assert is_clothing and not multiple
    assert attrs["category"] == "bottom" and conf["category"] <= 0.6      # 세부 종류를 믿고 대분류를 고친다
    assert attrs["color_primary"] == "gray" and conf["color_primary"] <= 0.3
    assert attrs["color_secondary"] is None
    assert attrs["seasons"] == ["spring", "fall"]
    assert attrs["styles"] == ["casual", "street", "formal"]
    assert len(attrs["name"]) == 30 and "  " not in attrs["name"]
    assert attrs["material"] is None


def test_normalize_unknown_subcategory_and_missing_confidence():
    _, _, attrs, conf = normalize({"category": "shoes", "subcategory": "loafer", "color_primary": "brown"})
    assert attrs["subcategory"] == "boots" and conf["subcategory"] <= 0.3
    assert attrs["name"] == "갈색 부츠"
    assert conf["thickness"] == 0.5  # 신뢰도가 없으면 0.5로 보고 '확인 필요'


# --- Haiku → Sonnet 재분석 --------------------------------------------------------
def test_confident_result_uses_one_call():
    api = FakeApi({"claude-haiku-5-5": tool_input()})
    t = make_tagger(api).analyze(b"webp")
    assert api.models() == ["claude-haiku-5-5"]
    assert not t.reviewed and t.model == "claude-haiku-5-5"
    assert t.attributes["subcategory"] == "wool_coat" and t.warmth == 5
    assert t.needs_review == ["thickness", "material"]
    assert t.calls[0].cost_usd == cost_usd("claude-haiku-5-5", t.calls[0].usage) > 0
    req = api.requests[0]
    assert req.headers["x-api-key"] == "sk-ant-test" and req.headers["anthropic-workspace-id"] == "wrkspc_test"
    body = json.loads(req.content)
    # 5.5 모델 규칙: temperature·강제 도구 호출 없이 구조화 출력과 effort
    assert "temperature" not in body and "tool_choice" not in body and "tools" not in body
    assert body["output_config"]["format"]["type"] == "json_schema" and body["output_config"]["effort"] == "low"
    schema = body["output_config"]["format"]["schema"]
    assert schema["additionalProperties"] is False and set(schema["required"]) == set(schema["properties"])
    assert body["messages"][0]["content"][0]["source"]["media_type"] == "image/webp"


def test_low_category_confidence_is_reviewed_by_sonnet():
    low = dict(CONF_HIGH, subcategory=0.55)
    api = FakeApi({"claude-haiku-5-5": tool_input(subcategory="jacket", confidence=low),
                   "claude-sonnet-5-5": tool_input()})
    t = make_tagger(api).analyze(b"webp")
    assert api.models() == ["claude-haiku-5-5", "claude-sonnet-5-5"]
    assert t.reviewed and t.model == "claude-sonnet-5-5" and t.attributes["subcategory"] == "wool_coat"
    assert len(t.calls) == 2


def test_threshold_decides_review():
    low = dict(CONF_HIGH, category=0.65)
    api = FakeApi({"claude-haiku-5-5": tool_input(confidence=low), "claude-sonnet-5-5": tool_input()})
    assert not make_tagger(api, threshold=0.6).analyze(b"x").reviewed
    assert make_tagger(api, threshold=0.7).analyze(b"x").reviewed


def test_review_failure_keeps_first_result():
    low = dict(CONF_HIGH, subcategory=0.4)
    api = FakeApi({"claude-haiku-5-5": tool_input(confidence=low), "claude-sonnet-5-5": 529})
    t = make_tagger(api).analyze(b"webp")
    assert not t.reviewed and t.model == "claude-haiku-5-5"
    assert [c.error for c in t.calls] == [None, "http_529"]
    assert "subcategory" in t.needs_review


def test_truncated_or_non_json_answer_is_bad_response():
    api = FakeApi({"claude-haiku-5-5": tool_input()})
    t = make_tagger(api)
    orig = api.__call__

    def cut(request):
        r = orig(request)
        data = r.json() | {"stop_reason": "max_tokens"}
        return httpx.Response(200, json=data)
    t.client._http._transport = httpx.MockTransport(cut)
    with pytest.raises(TaggingFailed) as e:
        t.analyze(b"webp")
    assert e.value.calls[0].error == "bad_response" and e.value.calls[0].usage.output_tokens == 250


def test_first_call_failure_raises_with_calls():
    api = FakeApi({"claude-haiku-5-5": 500})
    with pytest.raises(TaggingFailed) as e:
        make_tagger(api).analyze(b"webp")
    assert [c.error for c in e.value.calls] == ["http_500"]


def test_not_clothing_has_no_suggestion():
    conf = dict(CONF_HIGH, is_clothing=0.95)
    not_clothing = tool_input(is_clothing=False, multiple_items=True, confidence=conf)
    api = FakeApi({"claude-haiku-5-5": not_clothing, "claude-sonnet-5-5": not_clothing})
    t = make_tagger(api).analyze(b"webp")
    assert not t.is_clothing and t.attributes is None and t.warmth is None
    assert t.needs_review == [] and not t.multiple_items


def test_not_clothing_is_always_reviewed():
    """평가에서 Haiku가 가방을 신뢰도 0.95로 '옷 아님'이라 했다. 옷이 아니라는 답은 항상 Sonnet으로 확인한다."""
    conf = dict(CONF_HIGH, is_clothing=0.95)
    api = FakeApi({"claude-haiku-5-5": tool_input(is_clothing=False, confidence=conf),
                   "claude-sonnet-5-5": tool_input(category="accessory", subcategory="bag", name="갈색 크로스백")})
    t = make_tagger(api).analyze(b"webp")
    assert api.models() == ["claude-haiku-5-5", "claude-sonnet-5-5"]
    assert t.reviewed and t.is_clothing and t.attributes["subcategory"] == "bag"


# --- POST /api/items/analyze ------------------------------------------------------
@pytest.fixture
def user(client):
    login(client, "kakao")
    agree_all(client)
    return client


def uploaded_key(client) -> str:
    photo = make_jpeg(1200, 1600)
    ticket = tickets(client, [{"content_type": "image/jpeg", "size_bytes": len(photo)}]).json()["uploads"][0]
    assert put(client, ticket, photo).status_code == 200
    return ticket["upload_key"]


@pytest.fixture
def fake_api(client):
    api = FakeApi({"claude-haiku-5-5": tool_input(), "claude-sonnet-5-5": tool_input()})
    app = client.app
    app.dependency_overrides[analyze_mod.get_tagger] = lambda: make_tagger(api)
    yield api
    app.dependency_overrides.pop(analyze_mod.get_tagger, None)


def analyze(client, key: str, headers=ORIGIN):
    return client.post("/api/items/analyze", json={"upload_key": key}, headers=headers)


def test_analyze_returns_suggestion_and_records_usage(user, fake_api):
    key = uploaded_key(user)
    r = analyze(user, key)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["upload_key"] == key and body["is_clothing"] and not body["multiple_items"]
    assert body["suggestion"]["subcategory"] == "wool_coat" and body["warmth"] == 5
    assert body["needs_review"] == ["thickness", "material"] and body["possible_duplicates"] == []
    assert user.get(body["preview_url"]).headers["content-type"] == "image/webp"
    rows = sql("SELECT purpose, model, input_tokens, output_tokens, cost_usd, error_code FROM llm_usage")
    assert len(rows) == 1
    purpose, model, tin, tout, cost, err = rows[0]
    assert (purpose, model, tin, tout, err) == ("tagging", "claude-haiku-5-5", 1500, 250, None)
    assert float(cost) == pytest.approx(1500 * 0.10 / 1e6 + 250 * 0.50 / 1e6)

    # 같은 사진을 다시 분석하면 저장해 둔 결과를 돌려주고 모델을 부르지 않는다
    again = analyze(user, key)
    assert again.status_code == 200 and again.json()["suggestion"] == body["suggestion"]
    assert len(fake_api.requests) == 1 and len(sql("SELECT id FROM llm_usage")) == 1


def test_analyze_only_own_finished_uploads(client, fake_api):
    login(client, "kakao", user=1)
    agree_all(client)
    key = uploaded_key(client)
    # 아직 올리지 않은 업로드 키
    ticket = tickets(client, [{"content_type": "image/jpeg", "size_bytes": 1000}]).json()["uploads"][0]
    assert analyze(client, ticket["upload_key"]).json()["code"] == "UPLOAD_NOT_FOUND"
    for bad in ("tmp/../etc/passwd", "items/x.jpg", key.replace(".jpg", "/display.webp")):
        r = analyze(client, bad)
        assert r.status_code == 404 and r.json()["code"] == "UPLOAD_NOT_FOUND"
    # 다른 사용자는 남의 업로드를 분석할 수 없다
    client.post("/api/auth/logout", headers=ORIGIN)
    login(client, "kakao", user=2)
    agree_all(client)
    r = analyze(client, key)
    assert r.status_code == 404 and r.json()["code"] == "UPLOAD_NOT_FOUND"
    assert fake_api.requests == []


def test_analyze_requires_origin_and_login(client, fake_api):
    assert analyze(client, "tmp/x.jpg").status_code == 401
    login(client, "kakao")
    agree_all(client)
    assert analyze(client, uploaded_key(client), headers={}).status_code == 403


def test_budget_exceeded_blocks_ai(user, fake_api):
    key = uploaded_key(user)
    sql("INSERT INTO llm_usage (purpose, model, cost_usd) VALUES ('chat', 'claude-opus-5-5', 30)")
    r = analyze(user, key)
    assert r.status_code == 503 and r.json()["code"] == "AI_BUDGET_EXCEEDED"
    assert fake_api.requests == []


def test_ai_failure_is_503_and_logged(user, fake_api):
    fake_api.answers["claude-haiku-5-5"] = 529
    r = analyze(user, uploaded_key(user))
    assert r.status_code == 503 and r.json()["code"] == "AI_UNAVAILABLE"
    assert sql("SELECT model, error_code, cost_usd FROM llm_usage") == [("claude-haiku-5-5", "http_529", 0)]


def test_possible_duplicate_by_image_hash(user, fake_api):
    key = uploaded_key(user)
    me = user.get("/api/me").json()["id"]
    meta = json.loads(analyze_mod.get_storage().get(analyze_mod.derived_keys(key)["meta"]))
    keys = analyze_mod.derived_keys(key)
    sql("INSERT INTO clothing_items (user_id, name, category, subcategory, color_primary, thickness, warmth,"
        " seasons, original_key, display_key, thumb_key, image_hash)"
        " VALUES (%s, '네이비 코트', 'outer', 'wool_coat', 'navy', 'thick', 5, '{winter}', %s, %s, %s, %s)",
        (me, keys["original"], keys["display"], keys["thumb"], meta["dhash"] ^ 0b101))  # 2비트만 다른 사진
    dupes = analyze(user, key).json()["possible_duplicates"]
    assert [d["name"] for d in dupes] == ["네이비 코트"] and dupes[0]["thumb_url"].startswith("/api/storage/file")


def test_fake_tagger_without_api_key(user):
    """CI·로컬에서 키가 없으면 가짜 태깅으로 화면 흐름을 확인할 수 있다 (비용 기록 없음)."""
    r = analyze(user, uploaded_key(user))
    assert r.status_code == 200 and r.json()["suggestion"]["subcategory"] == "knit"
    assert sql("SELECT id FROM llm_usage") == []
