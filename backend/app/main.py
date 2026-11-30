"""FitCast AI 백엔드 (FastAPI).

계약(요청·응답 형식)은 backend/contract에 있고, 구현은 일차마다 이 앱에 옮겨 온다.
4일차: 상태 확인(GET /api/health)만 구현한다.
"""
from fastapi import FastAPI
from fastapi.responses import JSONResponse

from contract.app import API_VERSION
from contract.schemas import Health

from . import db

app = FastAPI(
    title="FitCast AI API",
    version=API_VERSION,
    description="날씨와 내 옷장을 근거로 코디를 추천하는 AI 스타일리스트. 계약 전체는 docs/api/openapi.yaml.",
)

# CORS는 쓰지 않는다: 브라우저는 프론트엔드와 같은 도메인의 /api로 요청하고 Next.js가 백엔드로 넘긴다
# (API 명세서 v1.1 공통 규칙).


@app.get("/api/health", response_model=Health, tags=["운영"], summary="상태 확인")
def health() -> JSONResponse:
    db_ok = db.ping()
    body = Health(status="ok" if db_ok else "degraded", version=API_VERSION, db="ok" if db_ok else "error")
    return JSONResponse(body.model_dump(), status_code=200 if db_ok else 503)
