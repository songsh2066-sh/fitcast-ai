"""오류 응답 (API 명세서 v1.1 2장).

모든 오류는 {code, message, details, request_id} 형식이며 code는 contract/errors.py 목록의 값만 쓴다.
"""
import logging
import secrets
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from contract.errors import CATALOG

log = logging.getLogger("fitcast")


class ApiError(Exception):
    def __init__(self, code: str, details: dict[str, Any] | None = None, message: str | None = None,
                 headers: dict[str, str] | None = None):
        assert code in CATALOG, code
        self.code = code
        self.details = details
        self.message = message or CATALOG[code].message
        self.headers = headers


def request_id(request: Request) -> str:
    rid = getattr(request.state, "request_id", None)
    if rid is None:
        rid = "req_" + secrets.token_hex(6)
        request.state.request_id = rid
    return rid


def error_response(request: Request, code: str, details: dict[str, Any] | None = None,
                   message: str | None = None, headers: dict[str, str] | None = None) -> JSONResponse:
    body = {"code": code, "message": message or CATALOG[code].message, "details": details,
            "request_id": request_id(request)}
    return JSONResponse(body, status_code=CATALOG[code].status, headers=headers)


def install(app: FastAPI) -> None:
    @app.middleware("http")
    async def add_request_id(request: Request, call_next):
        rid = request_id(request)
        response = await call_next(request)
        response.headers["X-Request-ID"] = rid
        return response

    @app.exception_handler(ApiError)
    async def _api_error(request: Request, exc: ApiError):
        return error_response(request, exc.code, exc.details, exc.message, exc.headers)

    @app.exception_handler(RequestValidationError)
    async def _validation(request: Request, exc: RequestValidationError):
        fields = [{"loc": list(e.get("loc", ())), "message": e.get("msg", "")} for e in exc.errors()]
        return error_response(request, "VALIDATION_FAILED", {"fields": fields})

    @app.exception_handler(StarletteHTTPException)
    async def _http(request: Request, exc: StarletteHTTPException):
        code = "NOT_FOUND" if exc.status_code in (404, 405) else "INTERNAL_ERROR"
        return error_response(request, code)

    @app.exception_handler(Exception)
    async def _unhandled(request: Request, exc: Exception):
        log.exception("처리하지 못한 오류 %s", request_id(request))
        return error_response(request, "INTERNAL_ERROR")
