"""요청·응답 모델. 필드 이름과 값 범위는 DB 스키마 v1.0을 따른다."""
from __future__ import annotations

from datetime import date, datetime
from typing import Annotated, Any, Literal, Optional, Union
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .enums import (AuthProvider, Category, Color, ConsentType, Feeling, FeedbackReason, Fit,
                    ImageContentType, ItemStatus, ItemStatusUpdate, MemoryCondition, MemoryEffect,
                    MessageRole, MessageStatus, OutfitSource, PrecipType, Season, Sky, Style,
                    Subcategory, Thickness, ToolStatus, WeatherSource, WeatherTheme)
from .errors import ErrorCode

HHMM = Annotated[str, Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$", examples=["08:00"],
                            description="24시간제 HH:MM (Asia/Seoul)")]
Cursor = Annotated[Optional[str], Field(description="다음 페이지 커서. 없으면 마지막 페이지")]


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


# ---------------------------------------------------------------------------
# 공통
# ---------------------------------------------------------------------------
class ErrorResponse(Model):
    """모든 오류 응답의 형식."""
    code: ErrorCode = Field(description="오류 코드 (오류 코드 목록 참고)")
    message: str = Field(description="사용자에게 보여 줄 수 있는 한국어 문구")
    details: Optional[dict[str, Any]] = Field(None, description="코드별 추가 정보")
    request_id: str = Field(description="서버 로그 추적용 요청 ID", examples=["req_01JD3X8Q7M"])

    model_config = ConfigDict(extra="forbid", json_schema_extra={"examples": [{
        "code": "VALIDATION_FAILED", "message": "입력값을 확인해 주세요.",
        "details": {"fields": [{"loc": ["body", "nickname"], "message": "20자 이하로 입력해 주세요."}]},
        "request_id": "req_01JD3X8Q7M"}]})


# ---------------------------------------------------------------------------
# 사용자·약관·설정
# ---------------------------------------------------------------------------
class ConsentRequirement(Model):
    type: ConsentType
    version: str = Field(examples=["2026-11"])
    required: bool = Field(description="필수 동의 여부")
    url: str = Field(description="약관 본문 주소", examples=["/legal/terms/2026-11"])


class Onboarding(Model):
    pending_consents: list[ConsentRequirement] = Field(description="아직 동의하지 않은 현재 버전 약관")
    has_preferences: bool = Field(description="지역 설정(온보딩 1단계)을 마쳤는지")
    item_count: int = Field(ge=0, description="등록한 보유 아이템 수 (가상·삭제 제외)")


class Me(Model):
    id: UUID
    nickname: str = Field(min_length=1, max_length=20)
    auth_provider: AuthProvider
    is_demo: bool
    email: Optional[str] = None
    demo_expires_at: Optional[datetime] = None
    created_at: datetime
    onboarding: Onboarding


class MeUpdate(Model):
    nickname: str = Field(min_length=1, max_length=20)


class ConsentItem(Model):
    type: ConsentType
    version: str = Field(min_length=1, max_length=20)


class ConsentsCreate(Model):
    consents: list[ConsentItem] = Field(min_length=1, max_length=3)


class Preferences(Model):
    region_name: str = Field(examples=["서울특별시 중구 명동"])
    grid_x: int = Field(ge=1, le=149)
    grid_y: int = Field(ge=1, le=253)
    sensitivity_level: int = Field(ge=-2, le=2, description="-2 추위 많이 탐 ~ +2 더위 많이 탐")
    feedback_offset_c: float = Field(ge=-4, le=4, description="피드백 누적 보정값 (읽기 전용)")
    temp_offset_c: float = Field(ge=-4, le=4, description="체감 보정값 = 민감도 x 1.5 + 피드백 누적값 (읽기 전용)")
    preferred_styles: list[Style] = Field(max_length=3)
    outing_start: HHMM
    outing_end: HHMM
    notify_time: Optional[HHMM] = Field(None, description="아침 알림 시각. null이면 끔 (v1.1)")
    updated_at: datetime


class PreferencesUpdate(Model):
    """보낸 필드만 바꾼다. 처음 저장할 때는 지역 세 필드가 필수다."""
    region_name: Optional[str] = Field(None, min_length=1, max_length=60)
    grid_x: Optional[int] = Field(None, ge=1, le=149)
    grid_y: Optional[int] = Field(None, ge=1, le=253)
    sensitivity_level: Optional[int] = Field(None, ge=-2, le=2)
    preferred_styles: Optional[list[Style]] = Field(None, max_length=3)
    outing_start: Optional[HHMM] = None
    outing_end: Optional[HHMM] = None
    notify_time: Optional[HHMM] = Field(None, description="v1.1. null을 보내면 알림을 끈다")

    @model_validator(mode="after")
    def region_together(self):
        parts = [self.region_name, self.grid_x, self.grid_y]
        if any(p is not None for p in parts) and not all(p is not None for p in parts):
            raise ValueError("region_name, grid_x, grid_y는 함께 보내야 합니다")
        return self


class Region(Model):
    name: str = Field(examples=["서울특별시 중구 명동"])
    grid_x: int = Field(ge=1, le=149, examples=[60])
    grid_y: int = Field(ge=1, le=253, examples=[127])


class RegionList(Model):
    items: list[Region] = Field(max_length=10)


# ---------------------------------------------------------------------------
# 날씨
# ---------------------------------------------------------------------------
class WeatherNow(Model):
    temp_c: float
    feels_like_c: float
    humidity_pct: int = Field(ge=0, le=100)
    wind_ms: float = Field(ge=0)
    sky: Sky
    precip_type: PrecipType
    pop_pct: int = Field(ge=0, le=100, description="강수 확률")


class WeatherHour(Model):
    time: datetime
    temp_c: float
    feels_like_c: float
    humidity_pct: int = Field(ge=0, le=100)
    wind_ms: float = Field(ge=0)
    sky: Sky
    precip_type: PrecipType
    pop_pct: int = Field(ge=0, le=100)


class WeatherToday(Model):
    min_temp_c: float
    max_temp_c: float
    diurnal_range_c: float = Field(description="일교차. 10 이상이면 화면에서 강조")
    pop_max_pct: int = Field(ge=0, le=100)


class OutingWeather(Model):
    start: HHMM
    end: HHMM
    min_feels_like_c: float = Field(description="외출 시간대 최저 체감 온도")
    max_wind_ms: float = Field(ge=0)
    pop_max_pct: int = Field(ge=0, le=100)
    recommendation_temp_c: Optional[float] = Field(
        None, description="추천 기준 온도 = 최저 체감 온도 + 체감 보정값. 로그인 사용자에게만")


class Weather(Model):
    region_name: str
    grid_x: int = Field(ge=1, le=149)
    grid_y: int = Field(ge=1, le=253)
    source: WeatherSource
    attribution: str = Field(description="화면에 표시할 출처", examples=["기상청"])
    base_time: datetime = Field(description="예보 발표 시각")
    fetched_at: datetime
    is_stale: bool = Field(description="공급원 장애로 만료된 캐시를 보냈는지. true면 조회 시각을 함께 표시")
    theme: WeatherTheme
    summary: str = Field(examples=["오후부터 바람이 강해져요"])
    now: WeatherNow
    today: WeatherToday
    outing: OutingWeather
    hourly: list[WeatherHour] = Field(min_length=1, max_length=24, description="향후 24시간, 1시간 단위")


# ---------------------------------------------------------------------------
# 옷장
# ---------------------------------------------------------------------------
class ImageUrls(Model):
    thumb_url: str = Field(description="썸네일 320px. 서명 URL")
    display_url: str = Field(description="화면용 960px. 서명 URL")
    original_url: Optional[str] = Field(None, description="원본. 배경 제거 원본 전환(v1.1)에만 사용")
    expires_at: Optional[datetime] = Field(None, description="서명 URL 만료 시각 (발급 후 1시간). 외부 URL이면 null")


class ProductInfo(Model):
    url: str
    price: Optional[int] = Field(None, ge=0, description="담을 때 가격 (원)")


class ItemSummary(Model):
    """코디 카드·후보 목록에 쓰는 요약."""
    id: UUID
    name: str
    category: Category
    subcategory: Subcategory
    color_primary: Color
    warmth: int = Field(ge=1, le=5)
    status: ItemStatus
    is_virtual: bool
    thumb_url: str


class ItemAttributes(Model):
    name: str = Field(min_length=1, max_length=30, examples=["네이비 울 코트"])
    category: Category
    subcategory: Subcategory
    color_primary: Color
    color_secondary: Optional[Color] = None
    thickness: Thickness
    seasons: list[Season] = Field(min_length=1, max_length=4)
    styles: list[Style] = Field(default_factory=list, max_length=6)
    material: Optional[str] = Field(None, max_length=30)
    waterproof: bool = False
    windproof: bool = False


class Item(ItemAttributes):
    id: UUID
    subcategory_name: str = Field(examples=["울 코트"])
    warmth: int = Field(ge=1, le=5)
    warmth_is_manual: bool
    image: ImageUrls
    bg_removed: bool
    status: ItemStatus
    deleted_at: Optional[datetime] = None
    restorable_until: Optional[datetime] = Field(None, description="삭제된 아이템의 복구 기한 (삭제 후 30일)")
    is_virtual: bool
    virtual_expires_at: Optional[datetime] = None
    product: Optional[ProductInfo] = None
    wear_count: int = Field(ge=0)
    last_worn_date: Optional[date] = None
    created_at: datetime
    updated_at: datetime


class ItemCounts(Model):
    all: int = Field(ge=0)
    top: int = Field(ge=0)
    bottom: int = Field(ge=0)
    outer: int = Field(ge=0)
    dress: int = Field(ge=0)
    shoes: int = Field(ge=0)
    accessory: int = Field(ge=0)


class ItemList(Model):
    items: list[Item]
    next_cursor: Cursor = None
    counts: ItemCounts = Field(description="필터 적용 전 대분류별 개수 (삭제·가상 제외)")


class ItemCreate(ItemAttributes):
    id: UUID = Field(description="클라이언트가 만든 아이템 ID. 같은 요청을 다시 보내면 기존 아이템을 돌려준다")
    upload_key: str = Field(description="업로드 발급 때 받은 키")
    warmth: Optional[int] = Field(None, ge=1, le=5, description="직접 지정할 때만. 비우면 서버가 계산")
    ai_confidence: Optional[dict[str, float]] = Field(None, description="분석 결과의 confidence 그대로")
    edited_fields: list[str] = Field(default_factory=list, description="사용자가 고친 속성 이름 (분석 지표용)")


class ItemUpdate(Model):
    """보낸 필드만 바꾼다. warmth에 null을 보내면 자동 계산으로 되돌린다."""
    name: Optional[str] = Field(None, min_length=1, max_length=30)
    category: Optional[Category] = None
    subcategory: Optional[Subcategory] = None
    color_primary: Optional[Color] = None
    color_secondary: Optional[Color] = None
    thickness: Optional[Thickness] = None
    warmth: Optional[int] = Field(None, ge=1, le=5)
    seasons: Optional[list[Season]] = Field(None, min_length=1, max_length=4)
    styles: Optional[list[Style]] = Field(None, max_length=6)
    material: Optional[str] = Field(None, max_length=30)
    waterproof: Optional[bool] = None
    windproof: Optional[bool] = None
    status: Optional[ItemStatusUpdate] = Field(None, description="active 또는 laundry (v1.1 세탁 상태)")
    bg_removed: Optional[bool] = Field(None, description="v1.1 배경 제거본 사용 여부")


class UploadFile(Model):
    content_type: ImageContentType
    size_bytes: int = Field(gt=0, le=10 * 1024 * 1024, description="10MB 이하")


class UploadRequest(Model):
    files: list[UploadFile] = Field(min_length=1, max_length=10)


class UploadTicket(Model):
    upload_key: str = Field(examples=["tmp/3f6c.../9b1e....jpg"])
    upload_url: str = Field(description="PUT으로 파일을 올릴 서명 URL")
    method: Literal["PUT"] = "PUT"
    headers: dict[str, str] = Field(description="업로드 때 함께 보낼 헤더 (Content-Type 등)")
    expires_at: datetime = Field(description="업로드 URL 만료 (발급 후 15분)")


class UploadTickets(Model):
    uploads: list[UploadTicket]


class AnalyzeRequest(Model):
    upload_key: str


class AnalyzeResult(Model):
    upload_key: str
    is_clothing: bool = Field(description="false면 '옷을 찾지 못했어요' 안내 (오류 아님)")
    multiple_items: bool = Field(description="여러 벌이 보이면 true. 가장 큰 의류 기준으로 태깅")
    suggestion: Optional[ItemAttributes] = None
    warmth: Optional[int] = Field(None, ge=1, le=5, description="세부 종류 기본값 + 두께 보정으로 계산한 값")
    confidence: dict[str, float] = Field(description="속성별 신뢰도 0~1")
    needs_review: list[str] = Field(description="신뢰도 0.7 미만이라 '확인 필요'로 표시할 속성")
    possible_duplicates: list[ItemSummary] = Field(description="이미 등록한 옷과 비슷하면 후보")
    preview_url: str = Field(description="분석한 사진 미리보기 서명 URL")


# ---------------------------------------------------------------------------
# 코디
# ---------------------------------------------------------------------------
class OutfitReasons(Model):
    weather: str = Field(max_length=200)
    tpo: Optional[str] = Field(None, max_length=200)


class OutfitItem(Model):
    slot: Category
    item: Optional[ItemSummary] = Field(description="null이면 영구 삭제된 아이템 ('삭제된 아이템'으로 표시)")


class Outfit(Model):
    id: UUID
    source: OutfitSource
    title: str = Field(min_length=1, max_length=15)
    occasion: Optional[str] = Field(None, max_length=30)
    target_temp_c: float
    badges: list[str] = Field(max_length=2)
    reasons: OutfitReasons
    items: list[OutfitItem] = Field(min_length=1)
    is_saved: bool
    confirmed: bool
    worn_date: Optional[date] = Field(None, description="확정한 날짜")
    for_date: Optional[date] = Field(None, description="오늘의 코디 대상 날짜")
    chat_message_id: Optional[UUID] = None
    warnings: list[str] = Field(default_factory=list,
                                description="예: '오늘 날씨에 조금 추울 수 있어요' (교체 후 적합도)")
    created_at: datetime


class OutfitList(Model):
    """저장한 코디 목록 (v1.1 계약에서 추가)."""
    items: list[Outfit]
    next_cursor: Cursor = None


class TodayOutfit(Model):
    outfit: Optional[Outfit] = Field(description="오늘 날짜·현재 날씨에 맞는 캐시가 없으면 null")


class TodayOutfitCreate(Model):
    exclude_outfit_ids: list[UUID] = Field(default_factory=list, max_length=10,
                                           description="'다른 코디'일 때 이미 본 코디. 같은 조합을 피한다")


class OutfitUpdate(Model):
    is_saved: bool


class OutfitItemSwap(Model):
    slot: Category
    item_id: UUID


class Alternative(Model):
    item: ItemSummary
    fit: Fit


class Alternatives(Model):
    slot: Category
    items: list[Alternative] = Field(max_length=20, description="같은 대분류, 날씨에 맞는 순")


class WearLog(Model):
    id: UUID
    outfit_id: UUID
    worn_date: date
    weather_snapshot: dict[str, Any]
    created_at: datetime


# ---------------------------------------------------------------------------
# 대화
# ---------------------------------------------------------------------------
class ChatSession(Model):
    id: UUID
    title: Optional[str] = Field(None, max_length=50)
    last_message_preview: Optional[str] = Field(None, max_length=80)
    created_at: datetime
    updated_at: datetime


class ChatSessionCreate(Model):
    title: Optional[str] = Field(None, max_length=50)


class ChatSessionList(Model):
    items: list[ChatSession]
    next_cursor: Cursor = None


class ToolCallSummary(Model):
    call_id: str
    name: str = Field(examples=["get_weather"])
    label: str = Field(examples=["날씨 확인 중"])
    status: ToolStatus
    duration_ms: Optional[int] = Field(None, ge=0)


class Product(Model):
    id: UUID = Field(description="후보 상품 ID (product_candidates)")
    title: str
    price: int = Field(ge=0)
    mall_name: Optional[str] = None
    link: str
    image_url: Optional[str] = None
    matches: list[ItemSummary] = Field(max_length=2, description="함께 입기 좋은 내 아이템")
    fetched_at: datetime


class OutfitCardsCard(Model):
    type: Literal["outfits"]
    outfits: list[Outfit] = Field(min_length=1, max_length=3)


class ProductCardsCard(Model):
    type: Literal["products"]
    products: list[Product] = Field(min_length=1, max_length=5)


class ClarifyCard(Model):
    type: Literal["clarify"]
    question: str
    options: list[str] = Field(min_length=2, max_length=4)


Card = Annotated[Union[OutfitCardsCard, ProductCardsCard, ClarifyCard], Field(discriminator="type")]


class ChatMessage(Model):
    id: UUID
    session_id: UUID
    role: MessageRole
    content: str
    status: MessageStatus
    error_code: Optional[ErrorCode] = None
    client_id: Optional[UUID] = None
    tool_calls: list[ToolCallSummary] = Field(default_factory=list)
    cards: list[Card] = Field(default_factory=list)
    created_at: datetime
    completed_at: Optional[datetime] = None


class ChatMessageList(Model):
    items: list[ChatMessage] = Field(description="최신 메시지가 먼저")
    next_cursor: Cursor = None


class SendMessage(Model):
    client_id: UUID = Field(description="클라이언트가 만든 메시지 ID. 재전송 중복을 막는다")
    content: str = Field(min_length=1, max_length=500)
    pinned_item_id: Optional[UUID] = Field(None, description="'이 옷으로 코디 추천받기'로 고정할 아이템 (FR-AGT-09)")


# ---------------------------------------------------------------------------
# v1.1 피드백·메모리·기록·알림·내보내기
# ---------------------------------------------------------------------------
class FeedbackPut(Model):
    feeling: Feeling
    reasons: list[FeedbackReason] = Field(default_factory=list, max_length=4)
    note: Optional[str] = Field(None, max_length=100)


class Memory(Model):
    id: UUID
    condition: MemoryCondition
    effect: MemoryEffect
    description: str = Field(examples=["바람 부는 날 추위를 더 탐"])
    evidence_count: int = Field(ge=1)
    created_at: datetime
    updated_at: datetime


class MemoryList(Model):
    items: list[Memory] = Field(max_length=20)


class FeedbackResult(Model):
    date: date
    feeling: Feeling
    reasons: list[FeedbackReason]
    note: Optional[str] = None
    offset_delta: float = Field(description="실제로 적용된 보정값 변화 (-0.5, 0, +0.5)")
    temp_offset_c: float = Field(description="적용 후 체감 보정값")
    memory_updates: list[Memory] = Field(description="이번 피드백으로 생기거나 갱신된 메모리")
    message: str = Field(examples=["다음부터 바람 부는 날은 한 단계 따뜻하게 추천할게요"])


class WearLogDay(Model):
    date: date
    outfit: Outfit
    weather_snapshot: dict[str, Any]
    feedback: Optional[FeedbackResult] = None


class WearLogMonth(Model):
    month: str = Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$", examples=["2026-11"])
    days: list[WearLogDay]


class PushKeys(Model):
    p256dh: str = Field(max_length=200)
    auth: str = Field(max_length=100)


class PushSubscriptionCreate(Model):
    endpoint: str = Field(pattern=r"^https://", max_length=2048)
    keys: PushKeys


class VapidKey(Model):
    public_key: str


class ExportBundle(Model):
    model_config = ConfigDict(extra="allow")
    exported_at: datetime
    me: Me
    preferences: Optional[Preferences] = None
    items: list[Item]
    outfits: list[Outfit]
    wear_logs: list[WearLog]
    feedbacks: list[FeedbackResult]
    memories: list[Memory]


# ---------------------------------------------------------------------------
# v2 쇼핑
# ---------------------------------------------------------------------------
class GapAnalysisRequest(Model):
    days: int = Field(7, ge=1, le=14, description="앞으로 며칠의 예보를 볼지")
    occasion: Optional[str] = Field(None, max_length=50, description="일정이나 상황 (예: 다음 주 등산)")


class Gap(Model):
    gap_type: str = Field(examples=["windproof_outer"])
    label: str = Field(examples=["방풍 아우터"])
    reason: str = Field(examples=["다음 주 풍속 7m/s 이상인 날이 3일인데 방풍 아우터가 없어요"])
    unlocks_outfit_count: int = Field(ge=0, description="이 유형이 있으면 새로 가능한 코디 수")


class GapAnalysisResult(Model):
    gaps: list[Gap] = Field(max_length=3)
    wardrobe_too_small: bool = Field(description="보유 아이템 10벌 미만이면 true")
    analyzed_item_count: int = Field(ge=0)


class ProductList(Model):
    gap_type: str
    products: list[Product] = Field(max_length=5)
    notice: str = Field(examples=["가격은 쇼핑몰에서 달라질 수 있어요"])
    fetched_at: datetime


class VirtualItemCreate(Model):
    product_candidate_id: UUID


class SimulationResult(Model):
    item_id: UUID
    outfits: list[Outfit] = Field(max_length=3)
    matchable_item_count: int = Field(ge=0, description="함께 입을 수 있는 보유 아이템 수")


# ---------------------------------------------------------------------------
# 운영
# ---------------------------------------------------------------------------
class Health(Model):
    status: Literal["ok", "degraded"]
    version: str
    db: Literal["ok", "error"]
