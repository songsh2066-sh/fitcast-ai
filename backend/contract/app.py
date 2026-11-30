"""FitCast AI API 계약 (2일차).

모든 라우트는 아직 구현이 없는 스텁이며 501을 돌려준다. 이 파일이 만드는 OpenAPI 문서가
프론트엔드와 백엔드가 지킬 계약이다. 각 라우트의 openapi_extra에는
x-release(릴리스), x-screens(화면), x-requirements(기능 요구사항), x-error-codes(오류 코드),
x-demo(데모 사용자 허용 여부), x-rate-limit(호출 한도)를 둔다.
"""
from datetime import date
from typing import Literal, Optional
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, Path, Query, Response
from fastapi.responses import RedirectResponse, StreamingResponse
from fastapi.security import APIKeyCookie

from .enums import Category, Color, ItemSort, ItemStatus, LoginProvider, Release, Season
from .errors import CATALOG, COMMON_ERRORS
from .schemas import (Alternatives, AnalyzeRequest, AnalyzeResult, ChatMessage, ChatMessageList,
                      ChatSession, ChatSessionCreate, ChatSessionList, ConsentsCreate, ErrorResponse,
                      ExportBundle, FeedbackPut, FeedbackResult, GapAnalysisRequest, GapAnalysisResult,
                      Health, Item, ItemCreate, ItemList, ItemUpdate, Me, MemoryList, MeUpdate, Outfit,
                      OutfitList,
                      OutfitItemSwap, OutfitUpdate, Preferences, PreferencesUpdate, ProductList,
                      PushSubscriptionCreate, Region, RegionList, SendMessage, SimulationResult,
                      TodayOutfit, TodayOutfitCreate, UploadRequest, UploadTickets, VapidKey,
                      VirtualItemCreate, WearLog, WearLogMonth, Weather)

API_VERSION = "1.1.0"
SESSION_COOKIE = "fc_session"

app = FastAPI(
    title="FitCast AI API",
    version=API_VERSION,
    summary="날씨와 내 옷장으로 코디를 추천하는 AI 스타일리스트 API",
    separate_input_output_schemas=False,
)

session = APIKeyCookie(name=SESSION_COOKIE, auto_error=False,
                       description="로그인·데모 시작 때 발급하는 HttpOnly 세션 쿠키 (Secure, SameSite=Lax, 30일)")


class EventStreamResponse(StreamingResponse):
    media_type = "text/event-stream"


def meta(release: Release, screens: list[str], requirements: list[str], errors: tuple[str, ...] = (),
         *, auth: bool = True, consent: bool = True, unsafe: bool = False, demo: str = "allowed",
         rate_limit: Optional[str] = None) -> dict:
    """라우트 공통 메타데이터와 오류 응답을 만든다."""
    codes: list[str] = list(errors)
    if auth:
        codes.append("UNAUTHENTICATED")
        if consent:
            codes.append("CONSENT_REQUIRED")
    if unsafe:
        codes.append("FORBIDDEN")
    if demo == "blocked":
        codes.append("DEMO_NOT_ALLOWED")
    if rate_limit:
        codes.append("RATE_LIMITED")
    codes.extend(COMMON_ERRORS)
    codes = list(dict.fromkeys(codes))  # 순서 유지, 중복 제거
    by_status: dict[int, list[str]] = {}
    for c in codes:
        by_status.setdefault(CATALOG[c].status, []).append(c)
    responses = {
        status: {"model": ErrorResponse,
                 "description": " / ".join(f"{c}: {CATALOG[c].meaning}" for c in cs)}
        for status, cs in sorted(by_status.items())
    }
    extra = {"x-release": release.value, "x-screens": screens, "x-requirements": requirements,
             "x-error-codes": codes, "x-demo": demo}
    if rate_limit:
        extra["x-rate-limit"] = rate_limit
    kwargs = {"responses": responses, "openapi_extra": extra}
    if auth:
        kwargs["dependencies"] = [Depends(session)]
    return kwargs


def not_implemented():
    raise HTTPException(status_code=501, detail="2일차 계약 스텁")


ItemId = Path(description="아이템 ID")
OutfitId = Path(description="코디 ID")
SessionId = Path(description="대화 ID")
MessageId = Path(description="메시지 ID")
CursorQ = Query(None, description="이전 응답의 next_cursor")
LimitQ = Query(30, ge=1, le=100, description="한 페이지 개수")

# =============================================================================
# 인증
# =============================================================================
@app.get("/api/auth/{provider}/login", tags=["인증"], status_code=302, response_class=RedirectResponse,
         summary="소셜 로그인 시작",
         description="제공자 인증 화면으로 302 이동한다. state 값을 짧은 수명 쿠키에 저장해 콜백에서 확인한다. "
                     "PRD 10장은 POST였으나 브라우저 이동으로 시작하므로 GET으로 바꿨다.",
         **meta(Release.mvp, ["SCR-002"], ["FR-AUTH-01"], ("VALIDATION_FAILED",), auth=False))
def login_start(provider: LoginProvider,
                next: Optional[str] = Query(None, pattern=r"^/[^/].*$|^/$", description="로그인 후 돌아갈 앱 경로")):
    not_implemented()


@app.get("/api/auth/{provider}/callback", tags=["인증"], status_code=302, response_class=RedirectResponse,
         summary="소셜 로그인 콜백",
         description="제공자가 돌려보내는 주소. 성공하면 세션 쿠키를 설정하고 신규 사용자는 /onboarding, "
                     "약관 미동의는 /consent, 기존 사용자는 next 또는 /로 302 이동한다. "
                     "실패하면 /login?error=<코드>로 이동한다 (JSON 오류를 보내지 않음).",
         **meta(Release.mvp, ["SCR-002"], ["FR-AUTH-01", "FR-AUTH-02"], auth=False))
def login_callback(provider: LoginProvider,
                   code: Optional[str] = Query(None), state: Optional[str] = Query(None),
                   error: Optional[str] = Query(None, description="사용자가 동의를 취소하면 제공자가 보냄")):
    not_implemented()


@app.post("/api/auth/logout", tags=["인증"], status_code=204, response_class=Response,
          summary="로그아웃", description="현재 세션을 무효화하고 쿠키를 지운다.",
          **meta(Release.mvp, ["SCR-500"], ["FR-AUTH-02"], consent=False, unsafe=True))
def logout():
    not_implemented()


@app.post("/api/auth/demo", tags=["인증"], status_code=201, response_model=Me,
          summary="가입 없이 체험 시작",
          description="임시 사용자(auth_provider=demo, 24시간)를 만들고 샘플 옷장 15벌과 기본 지역(서울 중구)을 "
                      "넣은 뒤 세션 쿠키를 설정한다. 체험 중 추천은 5회까지.",
          **meta(Release.mvp, ["SCR-001"], ["FR-AUTH-03"], auth=False, unsafe=True,
                 rate_limit="IP당 시간당 5회"))
def start_demo():
    not_implemented()


# =============================================================================
# 사용자
# =============================================================================
@app.get("/api/me", tags=["사용자"], response_model=Me, summary="내 정보와 온보딩 상태",
         description="앱 시작 시 호출해 로그인 여부와 다음 화면(약관, 온보딩, 홈)을 정한다.",
         **meta(Release.mvp, ["SCR-001", "SCR-002", "SCR-500"], ["FR-AUTH-02"], consent=False))
def get_me():
    not_implemented()


@app.patch("/api/me", tags=["사용자"], response_model=Me, summary="닉네임 수정",
           **meta(Release.mvp, ["SCR-500"], ["FR-SET-01"], unsafe=True, demo="blocked"))
def update_me(body: MeUpdate):
    not_implemented()


@app.delete("/api/me", tags=["사용자"], status_code=202, response_class=Response, summary="계정 삭제",
            description="탈퇴를 요청한다. 즉시 모든 세션을 무효화하고 로그인할 수 없게 하며, "
                        "파기 작업이 7일 이내 데이터와 이미지를 삭제한다.",
            **meta(Release.mvp, ["SCR-500"], ["FR-SET-02"], consent=False, unsafe=True))
def delete_me():
    not_implemented()


@app.post("/api/me/consents", tags=["사용자"], status_code=204, response_class=Response,
          summary="약관 동의 저장",
          description="GET /api/me의 onboarding.pending_consents에 있는 현재 버전 약관에 동의한다. "
                      "필수 약관을 모두 동의해야 다른 API를 쓸 수 있다.",
          **meta(Release.mvp, ["SCR-002"], ["FR-AUTH-01"], consent=False, unsafe=True, demo="blocked"))
def create_consents(body: ConsentsCreate):
    not_implemented()


@app.get("/api/me/preferences", tags=["사용자"], response_model=Preferences, summary="추천 설정 조회",
         **meta(Release.mvp, ["SCR-500"], ["FR-SET-01"], ("PREFERENCES_REQUIRED",)))
def get_preferences():
    not_implemented()


@app.patch("/api/me/preferences", tags=["사용자"], response_model=Preferences, summary="추천 설정 저장",
           description="보낸 필드만 바꾼다. 설정이 없으면 새로 만들며, 이때 지역 세 필드가 필요하다. "
                       "바꾼 값은 다음 추천부터 쓰인다.",
           **meta(Release.mvp, ["SCR-010", "SCR-011", "SCR-100", "SCR-500"], ["FR-SET-01", "FR-WTH-01"],
                  ("PREFERENCES_REQUIRED",), unsafe=True))
def update_preferences(body: PreferencesUpdate):
    not_implemented()


# =============================================================================
# 지역·날씨
# =============================================================================
@app.get("/api/regions", tags=["지역·날씨"], response_model=RegionList, summary="지역 검색",
         description="행정동 이름으로 검색해 기상청 격자 좌표와 함께 최대 10개를 돌려준다.",
         **meta(Release.mvp, ["SCR-010", "SCR-100"], ["FR-WTH-01"]))
def search_regions(q: str = Query(min_length=1, max_length=30, description="검색어 (예: 명동)")):
    not_implemented()


@app.get("/api/regions/reverse", tags=["지역·날씨"], response_model=Region, summary="현재 위치로 지역 찾기",
         description="브라우저 위치로 가장 가까운 행정동과 격자 좌표를 찾는다. 위도·경도는 저장하거나 로그에 남기지 않는다.",
         **meta(Release.mvp, ["SCR-010"], ["FR-WTH-01"], ("NOT_FOUND",)))
def reverse_region(lat: float = Query(ge=33.0, le=39.0, description="위도"),
                   lon: float = Query(ge=124.0, le=132.0, description="경도")):
    not_implemented()


@app.get("/api/weather", tags=["지역·날씨"], response_model=Weather, summary="날씨 조회",
         description="격자 좌표를 주지 않으면 사용자 기본 지역을 쓴다. 외출 시간대를 주지 않으면 설정값을 쓴다. "
                     "같은 격자는 10분 동안 캐시하며, 기상청이 3초 안에 응답하지 않으면 대체 공급원(v1.1), "
                     "그것도 실패하면 만료된 캐시를 is_stale=true로 보낸다.",
         **meta(Release.mvp, ["SCR-100", "SCR-110", "SCR-300"],
                ["FR-WTH-02", "FR-WTH-03", "FR-WTH-04", "FR-WTH-05", "FR-WTH-06"],
                ("PREFERENCES_REQUIRED", "WEATHER_UNAVAILABLE")))
def get_weather(grid_x: Optional[int] = Query(None, ge=1, le=149), grid_y: Optional[int] = Query(None, ge=1, le=253),
                outing_start: Optional[str] = Query(None, pattern=r"^([01]\d|2[0-3]):[0-5]\d$"),
                outing_end: Optional[str] = Query(None, pattern=r"^([01]\d|2[0-3]):[0-5]\d$")):
    not_implemented()


# =============================================================================
# 옷장
# =============================================================================
@app.post("/api/items/uploads", tags=["옷장"], status_code=201, response_model=UploadTickets,
          summary="사진 업로드 URL 발급",
          description="사진마다 스토리지 업로드용 서명 URL(15분)을 발급한다. 클라이언트는 받은 URL로 파일을 PUT 한 뒤 "
                      "분석을 요청한다. 저장하지 않은 업로드는 24시간 뒤 삭제된다.",
          **meta(Release.mvp, ["SCR-012", "SCR-210"], ["FR-WRD-01"],
                 ("UPLOAD_TOO_LARGE", "UNSUPPORTED_MEDIA_TYPE", "DAILY_LIMIT_REACHED"),
                 unsafe=True, demo="blocked"))
def create_uploads(body: UploadRequest):
    not_implemented()


@app.post("/api/items/analyze", tags=["옷장"], response_model=AnalyzeResult, summary="사진 자동 태깅",
          description="업로드한 사진 한 장의 속성을 추출한다. 사진마다 따로, 병렬로 호출한다. "
                      "옷이 아니면 오류 대신 is_clothing=false를 돌려준다.",
          **meta(Release.mvp, ["SCR-210", "SCR-211"], ["FR-WRD-02"],
                 ("UPLOAD_NOT_FOUND", "IMAGE_UNREADABLE", "DAILY_LIMIT_REACHED", "AI_UNAVAILABLE",
                  "AI_BUDGET_EXCEEDED"), unsafe=True, demo="blocked", rate_limit="사진 하루 100장"))
def analyze_item(body: AnalyzeRequest):
    not_implemented()


@app.post("/api/items", tags=["옷장"], status_code=201, response_model=Item, summary="아이템 저장",
          description="분석 결과를 확인·수정한 뒤 저장한다. id는 클라이언트가 만든다. 같은 id와 upload_key로 "
                      "다시 보내면 200과 기존 아이템을 돌려주므로 재시도해도 중복 저장되지 않는다.",
          **meta(Release.mvp, ["SCR-211"], ["FR-WRD-01", "FR-WRD-03"],
                 ("UPLOAD_NOT_FOUND", "ID_CONFLICT"), unsafe=True, demo="blocked"))
def create_item(body: ItemCreate):
    not_implemented()


@app.get("/api/items", tags=["옷장"], response_model=ItemList, summary="옷장 목록",
         description="필터를 함께 주면 모두 만족하는 아이템만 돌려준다. status를 주지 않으면 active와 laundry.",
         **meta(Release.mvp, ["SCR-200"], ["FR-WRD-04", "FR-WRD-06"]))
def list_items(category: Optional[Category] = Query(None),
               season: list[Season] = Query(default=[], description="여러 개면 하나라도 맞으면 포함"),
               color: list[Color] = Query(default=[], description="주 색상. 여러 개면 하나라도 맞으면 포함"),
               status: Optional[ItemStatus] = Query(None, description="deleted를 주면 복구 가능한 삭제 아이템"),
               include_virtual: bool = Query(False, description="v2 가상 아이템 포함"),
               q: Optional[str] = Query(None, min_length=1, max_length=30, description="이름 검색"),
               sort: ItemSort = Query(ItemSort.recent),
               cursor: Optional[str] = CursorQ, limit: int = LimitQ):
    not_implemented()


@app.get("/api/items/{item_id}", tags=["옷장"], response_model=Item, summary="아이템 상세",
         **meta(Release.mvp, ["SCR-220"], ["FR-WRD-05", "FR-WRD-06"], ("NOT_FOUND",)))
def get_item(item_id: UUID = ItemId):
    not_implemented()


@app.patch("/api/items/{item_id}", tags=["옷장"], response_model=Item, summary="아이템 수정",
           description="보낸 필드만 바꾼다. 대분류와 세부 종류가 맞지 않으면 422. "
                       "warmth를 보내면 직접 지정값으로, null을 보내면 자동 계산으로 바뀐다.",
           **meta(Release.mvp, ["SCR-211", "SCR-220"], ["FR-WRD-05", "FR-WRD-07", "FR-WRD-08"],
                  ("NOT_FOUND",), unsafe=True, demo="blocked"))
def update_item(body: ItemUpdate, item_id: UUID = ItemId):
    not_implemented()


@app.delete("/api/items/{item_id}", tags=["옷장"], status_code=204, response_class=Response,
            summary="아이템 삭제", description="30일 동안 복구할 수 있다. 추천에서는 즉시 빠진다.",
            **meta(Release.mvp, ["SCR-220"], ["FR-WRD-05"], ("NOT_FOUND",), unsafe=True, demo="blocked"))
def delete_item(item_id: UUID = ItemId):
    not_implemented()


@app.post("/api/items/{item_id}/restore", tags=["옷장"], response_model=Item, summary="삭제 아이템 복구",
          description="30일이 지나 영구 삭제된 아이템은 404.",
          **meta(Release.mvp, ["SCR-200", "SCR-220"], ["FR-WRD-05"], ("NOT_FOUND",), unsafe=True, demo="blocked"))
def restore_item(item_id: UUID = ItemId):
    not_implemented()


# =============================================================================
# 코디
# =============================================================================
@app.get("/api/outfits/today", tags=["코디"], response_model=TodayOutfit, summary="오늘의 코디 조회",
         description="오늘 날짜(오전 4시 기준)와 현재 추천 기준 온도에 맞는 캐시가 있으면 돌려주고, 없으면 outfit=null. "
                     "null이면 클라이언트가 POST로 생성한다.",
         **meta(Release.mvp, ["SCR-100"], ["FR-AGT-07"], ("PREFERENCES_REQUIRED",)))
def get_today_outfit():
    not_implemented()


@app.post("/api/outfits/today", tags=["코디"], status_code=201, response_model=Outfit,
          summary="오늘의 코디 생성",
          description="에이전트가 기본 TPO(평일 출근·등교, 주말 일상)로 코디 1안을 만든다. '다른 코디'는 "
                      "exclude_outfit_ids에 이미 본 코디를 넣어 다시 호출한다. 응답까지 최대 10초.",
          **meta(Release.mvp, ["SCR-100"], ["FR-AGT-01", "FR-AGT-02", "FR-AGT-05", "FR-AGT-07"],
                 ("PREFERENCES_REQUIRED", "INSUFFICIENT_WARDROBE", "WEATHER_UNAVAILABLE", "AI_UNAVAILABLE",
                  "AI_BUDGET_EXCEEDED", "DAILY_LIMIT_REACHED", "DEMO_LIMIT_REACHED"),
                 unsafe=True, rate_limit="추천 하루 30회 (데모 세션 5회)"))
def create_today_outfit(body: TodayOutfitCreate):
    not_implemented()


@app.get("/api/outfits", tags=["코디"], response_model=OutfitList, summary="저장한 코디 목록",
         description="마이 화면(SCR-500)의 '저장한 코디'. 저장한 코디만 최근에 저장하거나 바꾼 순(updated_at 내림차순)으로 "
                     "돌려준다. saved=true가 필수이며, 다른 목록이 필요해지면 조건을 더한다. 2026-11-17 결정으로 v1.1 계약에 추가했다.",
         **meta(Release.mvp, ["SCR-500"], ["FR-AGT-06"]))
def list_outfits(saved: Literal["true"] = Query(description="true만 받는다 (저장한 코디)"),
                 cursor: Optional[str] = CursorQ, limit: int = LimitQ):
    not_implemented()


@app.get("/api/outfits/{outfit_id}", tags=["코디"], response_model=Outfit, summary="코디 상세",
         **meta(Release.mvp, ["SCR-310"], ["FR-AGT-04"], ("NOT_FOUND",)))
def get_outfit(outfit_id: UUID = OutfitId):
    not_implemented()


@app.patch("/api/outfits/{outfit_id}", tags=["코디"], response_model=Outfit, summary="코디 저장·저장 취소",
           **meta(Release.mvp, ["SCR-300", "SCR-310"], ["FR-AGT-06"], ("NOT_FOUND",), unsafe=True, demo="blocked"))
def update_outfit(body: OutfitUpdate, outfit_id: UUID = OutfitId):
    not_implemented()


@app.patch("/api/outfits/{outfit_id}/items", tags=["코디"], response_model=Outfit, summary="아이템 교체",
           description="한 슬롯의 아이템을 같은 대분류의 다른 보유 아이템으로 바꾼다. 날씨에 맞지 않아도 막지 않고 "
                       "warnings에 안내 문구를 넣는다. 확정한 코디는 바꿀 수 없다.",
           **meta(Release.mvp, ["SCR-310"], ["FR-AGT-05"], ("NOT_FOUND", "OUTFIT_LOCKED"), unsafe=True))
def swap_outfit_item(body: OutfitItemSwap, outfit_id: UUID = OutfitId):
    not_implemented()


@app.get("/api/outfits/{outfit_id}/alternatives", tags=["코디"], response_model=Alternatives,
         summary="교체 후보", description="같은 대분류의 보유 아이템을 코디의 추천 기준 온도에 맞는 순서로 돌려준다.",
         **meta(Release.mvp, ["SCR-310"], ["FR-AGT-05"], ("NOT_FOUND",)))
def get_alternatives(outfit_id: UUID = OutfitId, slot: Category = Query(description="바꿀 슬롯")):
    not_implemented()


@app.post("/api/outfits/{outfit_id}/confirm", tags=["코디"], status_code=201, response_model=WearLog,
          summary="코디 확정",
          description="착용 기록을 만들고 당일 날씨를 함께 저장한다. 같은 코디가 이미 확정돼 있으면 200과 기존 기록을 "
                      "돌려준다(재시도 안전). 오늘 다른 코디를 확정했으면 409.",
          **meta(Release.mvp, ["SCR-100", "SCR-300", "SCR-310"], ["FR-AGT-06", "FR-WRD-06"],
                 ("NOT_FOUND", "ALREADY_CONFIRMED_TODAY", "OUTFIT_NOT_CONFIRMABLE"), unsafe=True, demo="blocked"))
def confirm_outfit(outfit_id: UUID = OutfitId):
    not_implemented()


@app.delete("/api/outfits/{outfit_id}/confirm", tags=["코디"], status_code=204, response_class=Response,
            summary="확정 취소", description="오늘 확정한 코디만 취소할 수 있다.",
            **meta(Release.mvp, ["SCR-100", "SCR-310"], ["FR-AGT-06", "FR-WRD-06"],
                   ("NOT_FOUND", "CONFIRM_NOT_CANCELLABLE"), unsafe=True, demo="blocked"))
def cancel_confirm(outfit_id: UUID = OutfitId):
    not_implemented()


# =============================================================================
# 대화
# =============================================================================
@app.post("/api/chat/sessions", tags=["대화"], status_code=201, response_model=ChatSession, summary="대화 시작",
          **meta(Release.mvp, ["SCR-300"], ["FR-AGT-01"], unsafe=True))
def create_chat_session(body: ChatSessionCreate):
    not_implemented()


@app.get("/api/chat/sessions", tags=["대화"], response_model=ChatSessionList, summary="대화 목록",
         description="마지막 메시지 시각이 최근인 순.",
         **meta(Release.mvp, ["SCR-300"], ["FR-AGT-01"]))
def list_chat_sessions(cursor: Optional[str] = CursorQ, limit: int = LimitQ):
    not_implemented()


@app.get("/api/chat/sessions/{session_id}/messages", tags=["대화"], response_model=ChatMessageList,
         summary="메시지 이력", description="최신 메시지부터. 카드 데이터를 함께 돌려주므로 다시 열어도 그대로 렌더링한다.",
         **meta(Release.mvp, ["SCR-300"], ["FR-AGT-01", "FR-AGT-04"], ("NOT_FOUND",)))
def list_messages(session_id: UUID = SessionId, cursor: Optional[str] = CursorQ, limit: int = LimitQ):
    not_implemented()


@app.post("/api/chat/sessions/{session_id}/messages", tags=["대화"], response_class=EventStreamResponse,
          summary="메시지 보내기 (스트리밍 응답)",
          description="사용자 메시지를 저장하고 에이전트 응답을 SSE로 보낸다. 이벤트 형식은 'SSE 이벤트' 절을 따른다. "
                      "스트림이 시작되기 전 오류는 JSON 오류 응답으로, 시작된 뒤 오류는 error 이벤트로 보낸다. "
                      "클라이언트 연결이 끊겨도 서버는 응답을 끝까지 만들어 저장하므로, 다시 연결되면 "
                      "GET /api/chat/messages/{id}로 결과를 받는다.",
          **meta(Release.mvp, ["SCR-220", "SCR-300"],
                 ["FR-AGT-01", "FR-AGT-02", "FR-AGT-03", "FR-AGT-04", "FR-AGT-05", "FR-AGT-08", "FR-AGT-09",
                  "FR-FBK-01"],
                 ("NOT_FOUND", "PREFERENCES_REQUIRED", "CHAT_BUSY", "DUPLICATE_MESSAGE", "DAILY_LIMIT_REACHED",
                  "DEMO_LIMIT_REACHED", "AI_BUDGET_EXCEEDED"),
                 unsafe=True, rate_limit="분당 10회, 추천 하루 30회 (데모 세션 5회)"))
def send_message(body: SendMessage, session_id: UUID = SessionId):
    not_implemented()


@app.get("/api/chat/messages/{message_id}", tags=["대화"], response_model=ChatMessage, summary="메시지 조회",
         description="스트림이 끊겼을 때 '이어서 받기'로 호출한다. status가 streaming이면 1초 간격으로 다시 조회한다.",
         **meta(Release.mvp, ["SCR-300"], ["FR-AGT-03"], ("NOT_FOUND",)))
def get_message(message_id: UUID = MessageId):
    not_implemented()


@app.post("/api/chat/messages/{message_id}/cancel", tags=["대화"], status_code=202, response_model=ChatMessage,
          summary="응답 생성 중지", description="입력창의 중지 버튼. 이미 끝난 메시지면 현재 상태를 그대로 돌려준다.",
          **meta(Release.mvp, ["SCR-300"], ["FR-AGT-03"], ("NOT_FOUND",), unsafe=True))
def cancel_message(message_id: UUID = MessageId):
    not_implemented()


# =============================================================================
# 운영
# =============================================================================
@app.get("/api/health", tags=["운영"], response_model=Health, summary="상태 확인",
         description="배포·모니터링용. DB 연결을 확인한다.",
         **meta(Release.mvp, [], [], auth=False))
def health():
    not_implemented()


# =============================================================================
# v1.1 기록·피드백·메모리·알림·내보내기
# =============================================================================
@app.get("/api/wear-logs", tags=["기록·피드백 (v1.1)"], response_model=WearLogMonth, summary="월별 코디 기록",
         **meta(Release.v1_1, ["SCR-510"], ["FR-WRD-06", "FR-FBK-01"]))
def list_wear_logs(month: str = Query(pattern=r"^\d{4}-(0[1-9]|1[0-2])$", description="YYYY-MM")):
    not_implemented()


@app.put("/api/feedbacks/{feedback_date}", tags=["기록·피드백 (v1.1)"], response_model=FeedbackResult,
         summary="착용 피드백 저장",
         description="하루에 하나이며 다시 보내면 갱신한다. 갱신할 때는 이전 보정 변화량을 되돌린 뒤 새 값을 적용한다. "
                     "오늘부터 7일 전까지만 받는다. PRD 10장의 POST /api/feedbacks를 날짜 단위 PUT으로 바꿨다.",
         **meta(Release.v1_1, ["SCR-320", "SCR-510"], ["FR-FBK-01", "FR-FBK-02", "FR-FBK-03"],
                unsafe=True, demo="blocked"))
def put_feedback(body: FeedbackPut, feedback_date: date = Path(description="피드백 대상 날짜 (YYYY-MM-DD)")):
    not_implemented()


@app.get("/api/me/memories", tags=["기록·피드백 (v1.1)"], response_model=MemoryList, summary="학습된 메모리 목록",
         **meta(Release.v1_1, ["SCR-500"], ["FR-FBK-04"]))
def list_memories():
    not_implemented()


@app.delete("/api/me/memories/{memory_id}", tags=["기록·피드백 (v1.1)"], status_code=204, response_class=Response,
            summary="메모리 삭제", description="삭제한 항목은 다음 추천부터 쓰이지 않는다.",
            **meta(Release.v1_1, ["SCR-500"], ["FR-FBK-04"], ("NOT_FOUND",), unsafe=True, demo="blocked"))
def delete_memory(memory_id: UUID = Path(description="메모리 ID")):
    not_implemented()


@app.delete("/api/me/memories", tags=["기록·피드백 (v1.1)"], status_code=204, response_class=Response,
            summary="메모리 전체 초기화",
            **meta(Release.v1_1, ["SCR-500"], ["FR-FBK-04"], unsafe=True, demo="blocked"))
def clear_memories():
    not_implemented()


@app.get("/api/me/export", tags=["기록·피드백 (v1.1)"], response_model=ExportBundle, summary="내 데이터 내보내기",
         description="옷장, 코디, 착용 기록, 피드백, 메모리를 JSON 파일로 내려준다 (Content-Disposition: attachment). "
                     "이미지 URL은 1시간 동안 유효하다.",
         **meta(Release.v1_1, ["SCR-500"], ["FR-SET-03"], demo="blocked", rate_limit="하루 5회"))
def export_me():
    not_implemented()


@app.get("/api/push/vapid-public-key", tags=["기록·피드백 (v1.1)"], response_model=VapidKey,
         summary="웹 푸시 공개 키", **meta(Release.v1_1, ["SCR-500"], ["FR-NTF-01"], auth=False))
def vapid_public_key():
    not_implemented()


@app.post("/api/me/push-subscriptions", tags=["기록·피드백 (v1.1)"], status_code=204, response_class=Response,
          summary="웹 푸시 구독 등록", description="같은 endpoint를 다시 보내면 키를 갱신한다.",
          **meta(Release.v1_1, ["SCR-500"], ["FR-NTF-01"], unsafe=True, demo="blocked"))
def create_push_subscription(body: PushSubscriptionCreate):
    not_implemented()


@app.delete("/api/me/push-subscriptions", tags=["기록·피드백 (v1.1)"], status_code=204, response_class=Response,
            summary="웹 푸시 구독 해제",
            **meta(Release.v1_1, ["SCR-500"], ["FR-NTF-01"], unsafe=True, demo="blocked"))
def delete_push_subscription(endpoint: str = Query(pattern=r"^https://", max_length=2048)):
    not_implemented()


# =============================================================================
# v2 쇼핑
# =============================================================================
@app.post("/api/gap-analysis", tags=["쇼핑 (v2)"], response_model=GapAnalysisResult, summary="부족 의류 진단",
          **meta(Release.v2, ["SCR-300", "SCR-400"], ["FR-SHP-01"],
                 ("PREFERENCES_REQUIRED", "WEATHER_UNAVAILABLE", "AI_UNAVAILABLE", "AI_BUDGET_EXCEEDED",
                  "DAILY_LIMIT_REACHED"), unsafe=True, demo="blocked"))
def gap_analysis(body: GapAnalysisRequest):
    not_implemented()


@app.get("/api/products", tags=["쇼핑 (v2)"], response_model=ProductList, summary="추천 상품 검색",
         description="부족 유형에 맞는 상품 3~5개를 내 옷장과 어울리는 순으로 돌려준다. 구매 링크 클릭은 분석 이벤트로 기록한다.",
         **meta(Release.v2, ["SCR-400"], ["FR-SHP-02", "FR-SHP-03"], ("SHOPPING_UNAVAILABLE",), demo="blocked"))
def list_products(gap_type: str = Query(min_length=1, max_length=40),
                  price_min: Optional[int] = Query(None, ge=0), price_max: Optional[int] = Query(None, ge=0)):
    not_implemented()


@app.post("/api/items/virtual", tags=["쇼핑 (v2)"], status_code=201, response_model=Item,
          summary="가상 아이템 담기", description="30일 뒤 만료된다. 일반 추천에는 쓰이지 않는다.",
          **meta(Release.v2, ["SCR-400", "SCR-410"], ["FR-SHP-04"], ("NOT_FOUND",), unsafe=True, demo="blocked"))
def create_virtual_item(body: VirtualItemCreate):
    not_implemented()


@app.post("/api/items/{item_id}/convert", tags=["쇼핑 (v2)"], response_model=Item, summary="구매했어요 (보유 전환)",
          **meta(Release.v2, ["SCR-410"], ["FR-SHP-04"], ("NOT_FOUND",), unsafe=True, demo="blocked"))
def convert_virtual_item(item_id: UUID = ItemId):
    not_implemented()


@app.post("/api/items/{item_id}/simulate", tags=["쇼핑 (v2)"], response_model=SimulationResult,
          summary="가상 코디 시뮬레이션", description="가상 아이템을 넣은 코디 최대 3안. 이 코디는 확정할 수 없다.",
          **meta(Release.v2, ["SCR-410"], ["FR-SHP-05"],
                 ("NOT_FOUND", "INSUFFICIENT_WARDROBE", "AI_UNAVAILABLE", "AI_BUDGET_EXCEEDED"),
                 unsafe=True, demo="blocked"))
def simulate_virtual_item(item_id: UUID = ItemId):
    not_implemented()
