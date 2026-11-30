"""대표 요청·응답 예시. 명세서에 그대로 싣고, checks.py가 모델과 OpenAPI 스키마로 검증한다."""

ITEM_ID = "3b0d7c2e-5f4a-4e1b-9c3d-2a1f0e9d8c71"
OUTFIT_ID = "c1a2b3c4-d5e6-4f70-8a91-b2c3d4e5f607"
NOW = "2026-11-17T04:30:00Z"
THUMB = "https://storage.example.com/items/u1/3b0d.../thumb.webp?X-Amz-Signature=..."

ITEM_SUMMARY = {
    "id": ITEM_ID, "name": "네이비 울 코트", "category": "outer", "subcategory": "wool_coat",
    "color_primary": "navy", "warmth": 5, "status": "active", "is_virtual": False, "thumb_url": THUMB,
}

EXAMPLES: dict[str, tuple[str, dict]] = {
    # 이름: (모델 이름, 예시)
    "내 정보 (신규 사용자, 약관 동의 전)": ("Me", {
        "id": "9f8e7d6c-5b4a-4392-8170-6f5e4d3c2b1a", "nickname": "상헌", "auth_provider": "kakao",
        "is_demo": False, "email": None, "demo_expires_at": None, "created_at": NOW,
        "onboarding": {
            "pending_consents": [
                {"type": "terms", "version": "2026-11", "required": True, "url": "/legal/terms/2026-11"},
                {"type": "privacy", "version": "2026-11", "required": True, "url": "/legal/privacy/2026-11"},
                {"type": "location", "version": "2026-11", "required": True, "url": "/legal/location/2026-11"}],
            "has_preferences": False, "item_count": 0}}),
    "추천 설정": ("Preferences", {
        "region_name": "서울특별시 중구 명동", "grid_x": 60, "grid_y": 127, "sensitivity_level": -1,
        "feedback_offset_c": -0.5, "temp_offset_c": -2.0, "preferred_styles": ["minimal", "casual"],
        "outing_start": "08:00", "outing_end": "20:00", "notify_time": None, "updated_at": NOW}),
    "날씨": ("Weather", {
        "region_name": "서울특별시 중구 명동", "grid_x": 60, "grid_y": 127, "source": "kma", "attribution": "기상청",
        "base_time": "2026-11-17T02:00:00Z", "fetched_at": NOW, "is_stale": False, "theme": "clear",
        "summary": "저녁에 체감 3°C까지 내려가요",
        "now": {"temp_c": 9.5, "feels_like_c": 7.8, "humidity_pct": 45, "wind_ms": 3.2, "sky": "clear",
                "precip_type": "none", "pop_pct": 10},
        "today": {"min_temp_c": 2.0, "max_temp_c": 12.0, "diurnal_range_c": 10.0, "pop_max_pct": 20},
        "outing": {"start": "08:00", "end": "20:00", "min_feels_like_c": 3.1, "max_wind_ms": 5.4,
                   "pop_max_pct": 20, "recommendation_temp_c": 1.1},
        "hourly": [{"time": "2026-11-17T05:00:00Z", "temp_c": 10.0, "feels_like_c": 8.4, "humidity_pct": 42,
                    "wind_ms": 3.5, "sky": "clear", "precip_type": "none", "pop_pct": 10}]}),
    "업로드 URL 발급": ("UploadTickets", {"uploads": [{
        "upload_key": "tmp/9f8e7d6c/7a1b2c3d.jpg",
        "upload_url": "https://storage.example.com/tmp/9f8e7d6c/7a1b2c3d.jpg?X-Amz-Signature=...",
        "method": "PUT", "headers": {"Content-Type": "image/jpeg"}, "expires_at": "2026-11-17T04:45:00Z"}]}),
    "자동 태깅 결과": ("AnalyzeResult", {
        "upload_key": "tmp/9f8e7d6c/7a1b2c3d.jpg", "is_clothing": True, "multiple_items": False,
        "suggestion": {"name": "네이비 울 코트", "category": "outer", "subcategory": "wool_coat",
                       "color_primary": "navy", "color_secondary": None, "thickness": "thick",
                       "seasons": ["winter"], "styles": ["minimal", "classic"], "material": "울",
                       "waterproof": False, "windproof": False},
        "warmth": 5, "confidence": {"category": 0.98, "subcategory": 0.91, "color_primary": 0.95,
                                    "thickness": 0.64, "material": 0.58},
        "needs_review": ["thickness", "material"], "possible_duplicates": [],
        "preview_url": "https://storage.example.com/tmp/9f8e7d6c/7a1b2c3d.jpg?X-Amz-Signature=..."}),
    "아이템 저장 요청": ("ItemCreate", {
        "id": ITEM_ID, "upload_key": "tmp/9f8e7d6c/7a1b2c3d.jpg", "name": "네이비 울 코트",
        "category": "outer", "subcategory": "wool_coat", "color_primary": "navy", "thickness": "thick",
        "seasons": ["winter"], "styles": ["minimal", "classic"], "material": "울",
        "ai_confidence": {"category": 0.98, "thickness": 0.64}, "edited_fields": ["material"]}),
    "아이템": ("Item", {
        "id": ITEM_ID, "name": "네이비 울 코트", "category": "outer", "subcategory": "wool_coat",
        "subcategory_name": "울 코트", "color_primary": "navy", "color_secondary": None, "thickness": "thick",
        "seasons": ["winter"], "styles": ["minimal", "classic"], "material": "울", "waterproof": False,
        "windproof": False, "warmth": 5, "warmth_is_manual": False,
        "image": {"thumb_url": THUMB, "display_url": THUMB.replace("thumb", "display"), "original_url": None,
                  "expires_at": "2026-11-17T05:30:00Z"},
        "bg_removed": False, "status": "active", "deleted_at": None, "restorable_until": None,
        "is_virtual": False, "virtual_expires_at": None, "product": None, "wear_count": 3,
        "last_worn_date": "2026-11-15", "created_at": NOW, "updated_at": NOW}),
    "코디": ("Outfit", {
        "id": OUTFIT_ID, "source": "chat", "title": "깔끔한 소개팅 룩", "occasion": "소개팅",
        "target_temp_c": 1.1, "badges": ["체감 3°C 대응"],
        "reasons": {"weather": "저녁 체감 온도가 3°C까지 내려가 울 코트를 골랐어요.",
                    "tpo": "니트와 슬랙스로 단정한 인상을 줘요."},
        "items": [{"slot": "outer", "item": ITEM_SUMMARY},
                  {"slot": "top", "item": {**ITEM_SUMMARY, "id": "4c1e8d3f-6a5b-4f2c-8d4e-3b2a1f0e9d82",
                                           "name": "아이보리 니트", "category": "top", "subcategory": "knit",
                                           "color_primary": "ivory", "warmth": 3}},
                  {"slot": "bottom", "item": None}],
        "is_saved": False, "confirmed": False, "worn_date": None, "for_date": None,
        "chat_message_id": "8a2e3b5f-2b8c-4d3f-8e66-1c9f3a4b0d12", "warnings": [], "created_at": NOW}),
    "채팅 메시지 (응답 완료)": ("ChatMessage", {
        "id": "8a2e3b5f-2b8c-4d3f-8e66-1c9f3a4b0d12", "session_id": "5e4d3c2b-1a09-4f8e-9d7c-6b5a4f3e2d1c",
        "role": "assistant", "content": "저녁 체감 온도가 3°C까지 내려가서 울 코트를 중심으로 골랐어요.",
        "status": "complete", "error_code": None, "client_id": None,
        "tool_calls": [{"call_id": "t1", "name": "get_weather", "label": "날씨 확인 중", "status": "done",
                        "duration_ms": 420}],
        "cards": [{"type": "clarify", "question": "약속은 저녁인가요?", "options": ["점심", "저녁"]}],
        "created_at": NOW, "completed_at": "2026-11-17T04:30:07Z"}),
    "메시지 보내기 요청": ("SendMessage", {
        "client_id": "0e1f2a3b-4c5d-4e6f-8a7b-9c0d1e2f3a4b",
        "content": "오늘 소개팅 있는데 춥지 않으면서 깔끔하게 입고 싶어"}),
    "오류 (오늘 이미 확정)": ("ErrorResponse", {
        "code": "ALREADY_CONFIRMED_TODAY", "message": "오늘은 이미 코디를 확정했어요.",
        "details": {"confirmed_outfit_id": OUTFIT_ID}, "request_id": "req_01JD3X8Q7M"}),
    "피드백 결과 (v1.1)": ("FeedbackResult", {
        "date": "2026-11-17", "feeling": "cold", "reasons": ["wind"], "note": None, "offset_delta": -0.5,
        "temp_offset_c": -2.5,
        "memory_updates": [{"id": "1d2c3b4a-5e6f-4a7b-8c9d-0e1f2a3b4c5d", "condition": "wind",
                            "effect": "prefer_windproof", "description": "바람 부는 날 추위를 더 탐",
                            "evidence_count": 1, "created_at": NOW, "updated_at": NOW}],
        "message": "다음부터 바람 부는 날은 한 단계 따뜻하게 추천할게요"}),
}
