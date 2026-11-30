"""값 목록. DB 스키마 v1.0의 도메인·CHECK 값과 같아야 한다 (checks.py가 DB와 대조한다)."""
from enum import Enum


class StrEnum(str, Enum):
    def __str__(self) -> str:  # 로그·메시지에 값만 나오게
        return self.value


class AuthProvider(StrEnum):
    kakao = "kakao"
    google = "google"
    demo = "demo"


class LoginProvider(StrEnum):
    """소셜 로그인으로 시작할 수 있는 제공자 (demo 제외)."""
    kakao = "kakao"
    google = "google"


class ConsentType(StrEnum):
    terms = "terms"
    privacy = "privacy"
    location = "location"


class Category(StrEnum):
    top = "top"
    bottom = "bottom"
    outer = "outer"
    dress = "dress"
    shoes = "shoes"
    accessory = "accessory"


class Subcategory(StrEnum):
    padding = "padding"
    wool_coat = "wool_coat"
    mustang = "mustang"
    trench_coat = "trench_coat"
    jacket = "jacket"
    jumper = "jumper"
    windbreaker = "windbreaker"
    cardigan = "cardigan"
    knit = "knit"
    sweatshirt = "sweatshirt"
    hoodie = "hoodie"
    long_sleeve_tee = "long_sleeve_tee"
    shirt = "shirt"
    short_sleeve_tee = "short_sleeve_tee"
    sleeveless = "sleeveless"
    jeans = "jeans"
    slacks = "slacks"
    cotton_pants = "cotton_pants"
    shorts = "shorts"
    skirt = "skirt"
    long_sleeve_dress = "long_sleeve_dress"
    short_sleeve_dress = "short_sleeve_dress"
    boots = "boots"
    sneakers = "sneakers"
    dress_shoes = "dress_shoes"
    sandals = "sandals"
    muffler = "muffler"
    gloves = "gloves"
    hat = "hat"
    bag = "bag"
    accessory_etc = "accessory_etc"


class Color(StrEnum):
    black = "black"
    white = "white"
    ivory = "ivory"
    gray = "gray"
    beige = "beige"
    brown = "brown"
    khaki = "khaki"
    navy = "navy"
    blue = "blue"
    sky_blue = "sky_blue"
    green = "green"
    red = "red"
    pink = "pink"
    orange = "orange"
    yellow = "yellow"
    purple = "purple"


class Style(StrEnum):
    casual = "casual"
    minimal = "minimal"
    street = "street"
    formal = "formal"
    sporty = "sporty"
    classic = "classic"


class Season(StrEnum):
    spring = "spring"
    summer = "summer"
    fall = "fall"
    winter = "winter"


class Thickness(StrEnum):
    thin = "thin"
    medium = "medium"
    thick = "thick"


class ItemStatus(StrEnum):
    active = "active"
    laundry = "laundry"
    deleted = "deleted"


class ItemStatusUpdate(StrEnum):
    """PATCH로 바꿀 수 있는 상태. 삭제는 DELETE, 복구는 restore로만 한다."""
    active = "active"
    laundry = "laundry"


class ItemSort(StrEnum):
    recent = "recent"
    most_worn = "most_worn"
    least_worn = "least_worn"


class ImageContentType(StrEnum):
    jpeg = "image/jpeg"
    png = "image/png"
    heic = "image/heic"
    webp = "image/webp"


class OutfitSource(StrEnum):
    today = "today"
    chat = "chat"
    simulation = "simulation"


class Fit(StrEnum):
    """교체 후보가 오늘 추천 기준 온도에 맞는 정도."""
    good = "good"
    cold = "cold"
    hot = "hot"


class Feeling(StrEnum):
    cold = "cold"
    ok = "ok"
    hot = "hot"


class FeedbackReason(StrEnum):
    wind = "wind"
    indoor_heating = "indoor_heating"
    precipitation = "precipitation"
    activity = "activity"


class FeedbackSource(StrEnum):
    sheet = "sheet"
    chat = "chat"


class MemoryCondition(StrEnum):
    wind = "wind"
    indoor_heating = "indoor_heating"
    precipitation = "precipitation"
    activity = "activity"


class MemoryEffect(StrEnum):
    warmer = "warmer"
    cooler = "cooler"
    prefer_windproof = "prefer_windproof"
    prefer_waterproof = "prefer_waterproof"
    prefer_layers = "prefer_layers"


class MessageRole(StrEnum):
    user = "user"
    assistant = "assistant"


class MessageStatus(StrEnum):
    streaming = "streaming"
    complete = "complete"
    error = "error"
    cancelled = "cancelled"


class ToolStatus(StrEnum):
    running = "running"
    done = "done"
    failed = "failed"


class WeatherSource(StrEnum):
    kma = "kma"
    owm = "owm"


class Sky(StrEnum):
    """기상청 하늘상태(SKY) 1 맑음, 3 구름많음, 4 흐림."""
    clear = "clear"
    partly_cloudy = "partly_cloudy"
    cloudy = "cloudy"


class PrecipType(StrEnum):
    """기상청 강수형태(PTY) 0 없음, 1 비, 2 비/눈, 3 눈, 4 소나기."""
    none = "none"
    rain = "rain"
    rain_snow = "rain_snow"
    snow = "snow"
    shower = "shower"


class WeatherTheme(StrEnum):
    clear = "clear"
    cloudy = "cloudy"
    rain = "rain"
    snow = "snow"
    cold_wave = "cold_wave"
    heat_wave = "heat_wave"


class Release(StrEnum):
    mvp = "MVP"
    v1_1 = "v1.1"
    v2 = "v2"
