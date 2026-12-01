"""FitCast AI 백엔드 (FastAPI).

계약(요청·응답 형식)은 backend/contract에 있고, 구현은 일차마다 이 앱에 옮겨 온다.
- 4일차: 상태 확인 (GET /api/health)
- 5일차: 소셜 로그인·세션·로그아웃, 내 정보, 약관 동의
- 6일차: 사진 업로드 URL 발급, 업로드 검사와 WebP 변환(원본·화면용·썸네일), 로컬 저장소
- 7일차: 사진 자동 태깅 (Haiku 5.5, 신뢰도 낮으면 Sonnet 5.5 재분석), AI 사용량·월 예산 기록
- 8일차: 아이템 저장(확인·수정 후, 재시도 안전)과 상세 조회, 사진을 items/로 옮김
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from contract.app import API_VERSION
from contract.schemas import Health

from . import db, errors
from .auth.routes import dev_router
from .auth.routes import router as auth_router
from .config import get_settings
from .items.analyze import router as analyze_router
from .items.routes import router as items_router
from .items.uploads import router as uploads_router
from .storage_routes import router as storage_router
from .users.routes import router as me_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.open_pool()
    yield
    db.close_pool()


app = FastAPI(
    title="FitCast AI API",
    version=API_VERSION,
    description="날씨와 내 옷장을 근거로 코디를 추천하는 AI 스타일리스트. 계약 전체는 docs/api/openapi.yaml.",
    lifespan=lifespan,
)

# CORS는 쓰지 않는다: 브라우저는 프론트엔드와 같은 도메인의 /api로 요청하고 Next.js가 백엔드로 넘긴다
# (API 명세서 v1.1 공통 규칙). 상태를 바꾸는 요청은 Origin 헤더를 검사한다 (app/auth/deps.py).
errors.install(app)
app.include_router(auth_router)
app.include_router(me_router)
app.include_router(uploads_router)
app.include_router(analyze_router)
app.include_router(items_router)
if get_settings().storage_backend == "local":
    app.include_router(storage_router)
if get_settings().is_dev:
    app.include_router(dev_router())


@app.get("/api/health", response_model=Health, tags=["운영"], summary="상태 확인")
def health() -> JSONResponse:
    db_ok = db.ping()
    body = Health(status="ok" if db_ok else "degraded", version=API_VERSION, db="ok" if db_ok else "error")
    return JSONResponse(body.model_dump(), status_code=200 if db_ok else 503)
