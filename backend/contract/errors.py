"""오류 코드 목록. 모든 오류 응답은 ErrorResponse 형식이며 code는 이 목록의 값만 쓴다."""
from dataclasses import dataclass
from enum import Enum
from typing import Optional


@dataclass(frozen=True)
class ErrorSpec:
    status: int
    meaning: str          # 개발자용 설명
    message: str          # 사용자에게 보여 줄 기본 문구
    retryable: bool = False
    details: Optional[str] = None  # details 객체에 들어가는 값


CATALOG: dict[str, ErrorSpec] = {
    # 401 / 403 인증·권한
    "UNAUTHENTICATED": ErrorSpec(401, "세션 쿠키가 없거나 만료·무효화됨", "다시 로그인해 주세요."),
    "FORBIDDEN": ErrorSpec(403, "Origin 검사 실패 등 요청 자체가 허용되지 않음", "요청을 처리할 수 없어요."),
    "CONSENT_REQUIRED": ErrorSpec(403, "필수 약관에 아직 동의하지 않음", "약관에 동의해야 이용할 수 있어요.",
                                  details="pending: 동의가 필요한 약관 목록"),
    "DEMO_NOT_ALLOWED": ErrorSpec(403, "데모 사용자가 등록·확정·저장 등 로그인 전용 기능을 호출함",
                                  "로그인하면 쓸 수 있어요."),
    # 404
    "NOT_FOUND": ErrorSpec(404, "리소스가 없거나 다른 사용자의 것", "찾을 수 없어요."),
    "UPLOAD_NOT_FOUND": ErrorSpec(404, "업로드 키가 없거나 만료됨(24시간), 또는 아직 업로드가 끝나지 않음",
                                  "사진을 다시 올려 주세요."),
    # 409 상태 충돌
    "PREFERENCES_REQUIRED": ErrorSpec(409, "지역 설정(온보딩 1단계) 전", "먼저 지역을 설정해 주세요."),
    "ALREADY_CONFIRMED_TODAY": ErrorSpec(409, "오늘 다른 코디를 이미 확정함", "오늘은 이미 코디를 확정했어요.",
                                         details="confirmed_outfit_id"),
    "OUTFIT_LOCKED": ErrorSpec(409, "확정된 코디의 아이템을 바꾸려 함", "확정한 코디는 바꿀 수 없어요."),
    "OUTFIT_NOT_CONFIRMABLE": ErrorSpec(409, "시뮬레이션 코디이거나 세탁 중·삭제·가상 아이템이 포함됨",
                                        "이 코디는 확정할 수 없어요.", details="reasons"),
    "CONFIRM_NOT_CANCELLABLE": ErrorSpec(409, "오늘이 아닌 날짜의 확정을 취소하려 함", "지난 기록은 취소할 수 없어요."),
    "CHAT_BUSY": ErrorSpec(409, "같은 대화에서 응답을 생성하는 중", "답변이 끝난 뒤 보내 주세요.", retryable=True),
    "DUPLICATE_MESSAGE": ErrorSpec(409, "같은 client_id로 이미 보낸 메시지", "이미 보낸 메시지예요.",
                                   details="user_message_id, assistant_message_id"),
    "ID_CONFLICT": ErrorSpec(409, "클라이언트가 만든 ID가 다른 내용으로 이미 쓰임", "다시 시도해 주세요."),
    # 413 / 415 / 422 입력
    "UPLOAD_TOO_LARGE": ErrorSpec(413, "파일 하나가 10MB 초과", "10MB 이하 사진만 올릴 수 있어요."),
    "UNSUPPORTED_MEDIA_TYPE": ErrorSpec(415, "JPEG, PNG, HEIC, WebP가 아님", "JPEG, PNG, HEIC, WebP 사진만 올릴 수 있어요."),
    "VALIDATION_FAILED": ErrorSpec(422, "요청 형식·값 검증 실패", "입력값을 확인해 주세요.",
                                   details="fields: [{loc, message}]"),
    "IMAGE_UNREADABLE": ErrorSpec(422, "업로드된 파일을 이미지로 읽을 수 없음", "사진을 읽을 수 없어요. 다른 사진을 올려 주세요."),
    "INSUFFICIENT_WARDROBE": ErrorSpec(422, "코디를 만들 최소 아이템(상의+하의 또는 원피스)이 없음",
                                       "코디를 만들려면 옷을 더 등록해 주세요.", details="missing_categories"),
    # 429 한도
    "RATE_LIMITED": ErrorSpec(429, "짧은 시간 요청 한도 초과 (Retry-After 헤더)", "잠시 후 다시 시도해 주세요.",
                              retryable=True),
    "DAILY_LIMIT_REACHED": ErrorSpec(429, "사용자별 일일 한도 초과 (추천 30회, 사진 분석 100장)",
                                     "오늘 사용할 수 있는 횟수를 모두 썼어요.", details="limit, resets_at"),
    "DEMO_LIMIT_REACHED": ErrorSpec(429, "데모 세션 추천 5회 초과", "체험 횟수를 모두 썼어요. 로그인하고 계속 써 보세요."),
    # 5xx 서버·외부
    "INTERNAL_ERROR": ErrorSpec(500, "처리하지 못한 서버 오류", "문제가 생겼어요. 잠시 후 다시 시도해 주세요.", retryable=True),
    "AI_BUDGET_EXCEEDED": ErrorSpec(503, "이번 달 AI 예산 상한 도달", "이번 달 AI 기능 사용량이 모두 찼어요."),
    "AI_UNAVAILABLE": ErrorSpec(503, "AI 모델 호출 실패·시간 초과", "AI 응답이 늦어지고 있어요. 다시 시도해 주세요.",
                                retryable=True),
    "WEATHER_UNAVAILABLE": ErrorSpec(503, "날씨 공급원이 모두 실패했고 캐시도 없음", "날씨 정보를 가져오지 못했어요.",
                                     retryable=True),
    "DB_UNAVAILABLE": ErrorSpec(503, "DB 연결 실패 (5초 안에 연결을 얻지 못함)",
                                "서버의 데이터베이스에 연결하지 못했어요. 잠시 후 다시 시도해 주세요.", retryable=True),
    "SHOPPING_UNAVAILABLE": ErrorSpec(503, "쇼핑 검색 API 실패 (v2)", "상품을 불러오지 못했어요.", retryable=True),
}

ErrorCode = Enum("ErrorCode", {k: k for k in CATALOG}, type=str)
ErrorCode.__doc__ = "오류 코드. 상태 코드와 의미는 오류 코드 목록을 따른다."

# 모든 인증 필요 API가 공통으로 낼 수 있는 오류
AUTH_ERRORS = ("UNAUTHENTICATED", "CONSENT_REQUIRED")
COMMON_ERRORS = ("VALIDATION_FAILED", "RATE_LIMITED", "INTERNAL_ERROR")
