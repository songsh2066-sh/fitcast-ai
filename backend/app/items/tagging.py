"""사진 자동 태깅 (FR-WRD-02).

흐름
1. 화면용 사진(960px WebP)을 태깅 모델(Haiku 5.5)에 보낸다. 답은 구조화 출력(output_config.format의 JSON 스키마)으로
   받아 정해진 값 목록(enum) 밖의 답이 나오지 않게 한다. 생각의 양(effort)은 low로 둔다.
2. 종류(대분류·세부 종류) 또는 '옷인지'의 신뢰도가 기준(TAGGING_REVIEW_THRESHOLD, 기본 0.7)보다 낮으면
   재분석 모델(Sonnet 5.5)로 한 번 더 보고 그 결과를 쓴다. 재분석이 실패하면 첫 결과를 그대로 쓴다.
3. 신뢰도 0.7 미만 속성은 needs_review로 돌려줘 화면에서 '확인 필요'로 표시한다.

평가 스크립트(scripts/eval_tagging.py)도 이 모듈을 그대로 써서, 서비스와 같은 조건으로 정확도를 잰다.
"""
import base64
from dataclasses import dataclass, field
from typing import Any

from ..ai.client import AiError, AnthropicClient, Usage
from ..ai.pricing import cost_usd
from ..config import get_settings

# 세부 종류: 코드 → (대분류, 화면 이름, 보온 지수 기본값). db/schema.sql의 clothing_subcategories와 같아야 한다
# (tests/test_tagging.py가 DB와 대조한다).
SUBCATEGORIES: dict[str, tuple[str, str, int]] = {
    "padding": ("outer", "패딩", 5), "wool_coat": ("outer", "울 코트", 4), "mustang": ("outer", "무스탕", 4),
    "trench_coat": ("outer", "트렌치코트", 3), "jacket": ("outer", "자켓", 3), "jumper": ("outer", "점퍼", 3),
    "windbreaker": ("outer", "바람막이", 2), "cardigan": ("outer", "가디건", 2),
    "knit": ("top", "니트", 3), "sweatshirt": ("top", "맨투맨", 3), "hoodie": ("top", "후드", 3),
    "long_sleeve_tee": ("top", "긴팔 티", 2), "shirt": ("top", "셔츠", 2), "short_sleeve_tee": ("top", "반팔", 1),
    "sleeveless": ("top", "민소매", 1),
    "jeans": ("bottom", "청바지", 3), "slacks": ("bottom", "슬랙스", 2), "cotton_pants": ("bottom", "면바지", 2),
    "shorts": ("bottom", "반바지", 1), "skirt": ("bottom", "스커트", 1),
    "long_sleeve_dress": ("dress", "긴팔 원피스", 2), "short_sleeve_dress": ("dress", "반팔·민소매 원피스", 1),
    "boots": ("shoes", "부츠", 4), "sneakers": ("shoes", "운동화", 2), "dress_shoes": ("shoes", "구두·로퍼", 2),
    "sandals": ("shoes", "샌들·슬리퍼", 1),
    "muffler": ("accessory", "목도리·머플러", 4), "gloves": ("accessory", "장갑", 4), "hat": ("accessory", "모자", 2),
    "bag": ("accessory", "가방", 1), "accessory_etc": ("accessory", "기타 액세서리", 1),
}
CATEGORIES = {"outer": "아우터", "top": "상의", "bottom": "하의", "dress": "원피스", "shoes": "신발",
              "accessory": "액세서리"}
COLORS = {"black": "검정", "white": "흰색", "ivory": "아이보리", "gray": "회색", "beige": "베이지", "brown": "갈색",
          "khaki": "카키", "navy": "네이비", "blue": "파랑", "sky_blue": "하늘색", "green": "초록", "red": "빨강",
          "pink": "분홍", "orange": "주황", "yellow": "노랑", "purple": "보라"}
THICKNESS = {"thin": "얇음", "medium": "보통", "thick": "두꺼움"}
SEASONS = ["spring", "summer", "fall", "winter"]
STYLES = ["casual", "minimal", "street", "formal", "sporty", "classic"]
THICKNESS_ADJ = {"thin": -1, "medium": 0, "thick": 1}

CONFIDENCE_FIELDS = ("is_clothing", "category", "subcategory", "color_primary", "thickness", "seasons", "material")
REVIEW_FIELDS = ("is_clothing", "category", "subcategory")  # 이 신뢰도가 낮으면 재분석
# 7일차 평가: Haiku가 가방 2장을 높은 신뢰도(0.9 이상)로 '옷 아님'이라고 했다. 옷이 아니라는 답은 사용자를 막는
# 결과라서 신뢰도와 상관없이 재분석 모델로 한 번 더 확인한다 (드문 경우라 비용 영향이 작다).
NEEDS_REVIEW_BELOW = 0.7  # 이보다 낮은 속성은 화면에서 '확인 필요'


def warmth_of(subcategory: str, thickness: str) -> int:
    """보온 지수 = clamp(세부 종류 기본값 + 두께 보정(얇음 -1, 보통 0, 두꺼움 +1), 1, 5)."""
    base = SUBCATEGORIES[subcategory][2]
    return max(1, min(5, base + THICKNESS_ADJ.get(thickness, 0)))


def _subcategory_guide() -> str:
    lines = []
    for cat, cat_ko in CATEGORIES.items():
        subs = ", ".join(f"{code}({name})" for code, (c, name, _) in SUBCATEGORIES.items() if c == cat)
        lines.append(f"- {cat}({cat_ko}): {subs}")
    return "\n".join(lines)


SYSTEM_PROMPT = f"""당신은 옷장 앱의 의류 태깅 담당자입니다. 사진 한 장을 보고 정해진 JSON 형식으로 속성을 기록합니다.

대상 고르기
- 사진의 중심이 되는 옷 한 벌(가장 크게, 가장 온전히 보이는 것)을 태깅합니다.
- 사람이 입고 있는 사진에서 함께 입은 다른 옷이 일부 보이는 것은 괜찮습니다. 화면을 가장 많이 차지하는 옷을 고릅니다.
  하의만 크게 찍힌 사진이면 하의, 원피스를 입은 사진이면 원피스입니다.
- 신발 한 켤레(두 짝), 장갑 한 쌍은 한 벌입니다. 이때 multiple_items는 false입니다.
- multiple_items는 따로 놓이거나 걸린 옷이 두 벌 이상이거나,
  비슷한 크기로 두 벌 이상이 보여 대상을 정하기 어려울 때만 true입니다.
- 이 앱에서 '옷'은 몸에 걸치는 아이템 전체입니다. 옷, 신발, 가방(크로스백·토트백·백팩 포함), 모자, 목도리, 장갑은
  모두 is_clothing=true입니다. 이런 아이템이 하나도 없는 사진(풍경, 음식, 가구 등)만 is_clothing=false로 하고,
  나머지 항목은 가장 가까운 값으로 채웁니다.

세부 종류 (category와 subcategory는 반드시 아래 짝으로)
{_subcategory_guide()}
- 원피스는 소매 길이로 나눕니다. 민소매·반팔은 short_sleeve_dress, 긴팔은 long_sleeve_dress.
- 트레이닝 바지·조거·린넨 바지처럼 청바지·슬랙스가 아닌 긴 바지는 cotton_pants. 주름이 잡힌 정장 바지는 slacks.
- 가죽 라이더·블레이저·데님 재킷은 jacket, 봄버·트랙 재킷·항공 점퍼는 jumper, 충전재가 든 두툼한 겉옷은 padding.

색
- color_primary는 옷 면적이 가장 넓은 색, color_secondary는 두 번째로 눈에 띄는 색(없으면 null)입니다.
- 목록에 없는 색은 가장 가까운 값으로 고릅니다(버건디→red, 카멜→beige 또는 brown, 차콜→gray, 데님 중청→blue).
- 배경색이나 조명 색에 끌려가지 말고 옷 자체의 색을 봅니다.

그 밖의 속성
- name: 한국어로 '색 + 종류' 중심의 짧은 이름 (예: 네이비 울 코트, 연청 와이드 청바지). 상표 이름은 넣지 않습니다.
- thickness: 같은 종류 안에서 얇음/보통/두꺼움. seasons: 입기 알맞은 계절 1~4개. styles: 0~3개.
- material: 보이는 대로 짧게(예: 울, 데님, 면, 가죽, 니트). 판단이 어려우면 null.
- waterproof/windproof: 사진으로 분명할 때만 true.

신뢰도(confidence)
- 각 항목을 0~1로 정직하게 매깁니다. 사진으로 분명히 확인되면 0.9 이상, 두 값 사이에서 고민되면 0.5~0.7,
  거의 추측이면 0.5 미만입니다. 모든 항목을 높게 주지 마세요. 낮은 항목은 사용자에게 확인을 요청하는 데 씁니다."""

def _nullable(schema: dict[str, Any]) -> dict[str, Any]:
    return {"anyOf": [schema, {"type": "null"}]}


# 구조화 출력용 JSON 스키마. 모든 객체는 additionalProperties=false, 모든 필드는 required여야 한다.
# 숫자 범위·배열 길이 제한은 스키마 대신 normalize()에서 맞춘다.
OUTPUT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "is_clothing": {"type": "boolean",
                        "description": "옷·신발·가방·모자·목도리·장갑 중 하나라도 보이면 true"},
        "multiple_items": {"type": "boolean", "description": "대상을 정하기 어렵게 여러 벌이 보이는지"},
        "name": {"type": "string", "description": "한국어 짧은 이름, 30자 이내"},
        "category": {"type": "string", "enum": list(CATEGORIES)},
        "subcategory": {"type": "string", "enum": list(SUBCATEGORIES)},
        "color_primary": {"type": "string", "enum": list(COLORS)},
        "color_secondary": _nullable({"type": "string", "enum": list(COLORS)}),
        "thickness": {"type": "string", "enum": list(THICKNESS)},
        "seasons": {"type": "array", "items": {"type": "string", "enum": SEASONS}},
        "styles": {"type": "array", "items": {"type": "string", "enum": STYLES}},
        "material": _nullable({"type": "string"}),
        "waterproof": {"type": "boolean"},
        "windproof": {"type": "boolean"},
        "confidence": {
            "type": "object",
            "additionalProperties": False,
            "description": "항목별 신뢰도 0~1",
            "properties": {f: {"type": "number"} for f in CONFIDENCE_FIELDS},
            "required": list(CONFIDENCE_FIELDS),
        },
    },
    "required": ["is_clothing", "multiple_items", "name", "category", "subcategory", "color_primary",
                 "color_secondary", "thickness", "seasons", "styles", "material", "waterproof", "windproof",
                 "confidence"],
}
MAX_TOKENS = 4096  # 생각(thinking) 토큰도 여기서 빠진다. 답 자체는 300토큰 안팎


@dataclass
class ModelCall:
    model: str
    usage: Usage | None
    total_ms: int | None
    error: str | None = None

    @property
    def cost_usd(self) -> float:
        return cost_usd(self.model, self.usage or Usage())


@dataclass
class Tagging:
    is_clothing: bool
    multiple_items: bool
    attributes: dict[str, Any] | None  # ItemAttributes 형식 (옷이 아니면 None)
    confidence: dict[str, float]
    needs_review: list[str]
    warmth: int | None
    model: str        # 최종 결과를 낸 모델
    reviewed: bool    # 재분석 모델 결과를 썼는지
    calls: list[ModelCall] = field(default_factory=list)


class TaggingFailed(Exception):
    def __init__(self, error: AiError, calls: list[ModelCall]):
        super().__init__(str(error))
        self.error = error
        self.calls = calls


def _conf(value: Any, default: float = 0.5) -> float:
    try:
        return max(0.0, min(1.0, float(value)))
    except (TypeError, ValueError):
        return default


def normalize(raw: dict[str, Any]) -> tuple[bool, bool, dict[str, Any], dict[str, float]]:
    """모델 답을 계약(ItemAttributes) 형식으로 다듬는다. 목록 밖 값은 고치거나 버리고, 고친 항목은 신뢰도를 낮춘다."""
    conf_in = raw.get("confidence") if isinstance(raw.get("confidence"), dict) else {}
    conf = {f: _conf(conf_in.get(f)) for f in CONFIDENCE_FIELDS}

    sub = raw.get("subcategory")
    cat = raw.get("category")
    if sub not in SUBCATEGORIES:
        # 세부 종류가 이상하면 대분류의 첫 세부 종류로 두고 확인을 요청한다
        sub = next((code for code, (c, _, _) in SUBCATEGORIES.items() if c == cat), "accessory_etc")
        conf["subcategory"] = min(conf["subcategory"], 0.3)
    if SUBCATEGORIES[sub][0] != cat:
        # 짝이 안 맞으면 더 구체적인 세부 종류를 믿는다
        cat = SUBCATEGORIES[sub][0]
        conf["category"] = min(conf["category"], conf["subcategory"], 0.6)

    color = raw.get("color_primary")
    if color not in COLORS:
        color = "gray"
        conf["color_primary"] = min(conf["color_primary"], 0.3)
    color2 = raw.get("color_secondary")
    if color2 not in COLORS or color2 == color:
        color2 = None

    thickness = raw.get("thickness") if raw.get("thickness") in THICKNESS else "medium"
    seasons = [s for s in SEASONS if s in (raw.get("seasons") or [])] or ["spring", "fall"]
    styles = [s for s in STYLES if s in (raw.get("styles") or [])][:3]
    material = raw.get("material")
    material = material.strip()[:30] if isinstance(material, str) and material.strip() else None

    name = raw.get("name")
    name = " ".join(name.split())[:30] if isinstance(name, str) and name.strip() else ""
    if not name:
        name = f"{COLORS[color]} {SUBCATEGORIES[sub][1]}"[:30]

    attrs = {"name": name, "category": cat, "subcategory": sub, "color_primary": color, "color_secondary": color2,
             "thickness": thickness, "seasons": seasons, "styles": styles, "material": material,
             "waterproof": bool(raw.get("waterproof")), "windproof": bool(raw.get("windproof"))}
    return bool(raw.get("is_clothing", True)), bool(raw.get("multiple_items", False)), attrs, conf


def image_message(webp: bytes) -> list[dict[str, Any]]:
    return [{"role": "user", "content": [
        {"type": "image", "source": {"type": "base64", "media_type": "image/webp",
                                     "data": base64.b64encode(webp).decode()}},
        {"type": "text", "text": "이 사진의 옷을 정해진 JSON 형식으로 기록해 주세요."},
    ]}]


def needs_review_of(is_clothing: bool, conf: dict[str, float]) -> list[str]:
    if not is_clothing:
        return []
    return [f for f in CONFIDENCE_FIELDS if f != "is_clothing" and conf.get(f, 0) < NEEDS_REVIEW_BELOW]


def should_review(is_clothing: bool, conf: dict[str, float], threshold: float) -> bool:
    if not is_clothing:
        return True
    return min(conf.get(f, 0) for f in REVIEW_FIELDS) < threshold


@dataclass
class ModelResult:
    is_clothing: bool
    multiple_items: bool
    attributes: dict[str, Any]
    confidence: dict[str, float]
    raw: dict[str, Any]
    call: ModelCall


class Tagger:
    """Haiku로 먼저 보고, 종류 신뢰도가 낮으면 Sonnet으로 한 번 더 본다."""

    def __init__(self, client: AnthropicClient, model: str | None = None, review_model: str | None = None,
                 threshold: float | None = None, effort: str | None = None):
        s = get_settings()
        self.client = client
        self.model = model or s.tagging_model
        self.review_model = review_model or s.tagging_review_model
        self.threshold = s.tagging_review_threshold if threshold is None else threshold
        self.effort = effort or s.tagging_effort

    def run_model(self, model: str, webp: bytes) -> ModelResult:
        """한 모델로 한 번 분석한다. 실패하면 AiError (호출 기록은 e.call에 붙는다)."""
        try:
            reply = self.client.messages(
                model=model, max_tokens=MAX_TOKENS, system=SYSTEM_PROMPT, messages=image_message(webp),
                output_config={"format": {"type": "json_schema", "schema": OUTPUT_SCHEMA}, "effort": self.effort})
        except AiError as e:
            e.call = ModelCall(model, None, None, e.code)  # type: ignore[attr-defined]
            raise
        call = ModelCall(model, reply.usage, reply.total_ms)
        try:
            raw = reply.json_output()
        except AiError as e:
            call.error = e.code
            e.call = call  # type: ignore[attr-defined]
            raise
        is_clothing, multiple, attrs, conf = normalize(raw)
        return ModelResult(is_clothing, multiple, attrs, conf, raw, call)

    def analyze(self, webp: bytes) -> Tagging:
        calls: list[ModelCall] = []
        try:
            first = self.run_model(self.model, webp)
        except AiError as e:
            calls.append(e.call)  # type: ignore[attr-defined]
            raise TaggingFailed(e, calls) from None
        calls.append(first.call)
        final, reviewed = first, False
        if self.review_model and self.review_model != self.model and \
                should_review(first.is_clothing, first.confidence, self.threshold):
            try:
                final = self.run_model(self.review_model, webp)
                reviewed = True
                calls.append(final.call)
            except AiError as e:  # 재분석이 실패해도 첫 결과는 쓸 수 있다
                calls.append(e.call)  # type: ignore[attr-defined]
        return to_tagging(final, reviewed, calls)


def to_tagging(result: ModelResult, reviewed: bool, calls: list[ModelCall]) -> Tagging:
    attrs = result.attributes if result.is_clothing else None
    warmth = warmth_of(attrs["subcategory"], attrs["thickness"]) if attrs else None
    return Tagging(result.is_clothing, result.multiple_items if result.is_clothing else False, attrs,
                   result.confidence, needs_review_of(result.is_clothing, result.confidence), warmth,
                   result.call.model, reviewed, calls)


class FakeTagger:
    """API 키가 없는 로컬·CI용. 항상 같은 결과를 돌려준다 (화면 흐름 확인용, 비용 0)."""

    model = "fake"

    def analyze(self, webp: bytes) -> Tagging:
        raw = {"is_clothing": True, "multiple_items": False, "name": "네이비 니트", "category": "top",
               "subcategory": "knit", "color_primary": "navy", "color_secondary": None, "thickness": "medium",
               "seasons": ["fall", "winter"], "styles": ["casual"], "material": "니트", "waterproof": False,
               "windproof": False, "confidence": {"is_clothing": 0.99, "category": 0.95, "subcategory": 0.9,
                                                  "color_primary": 0.9, "thickness": 0.6, "seasons": 0.8,
                                                  "material": 0.65}}
        is_clothing, multiple, attrs, conf = normalize(raw)
        result = ModelResult(is_clothing, multiple, attrs, conf, raw, ModelCall("fake", None, 0))
        return to_tagging(result, False, [])
