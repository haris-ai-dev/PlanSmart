"""Centralized exception types and handlers producing one consistent error format.

Every error response has the shape:
    {"error": {"code": "NOT_FOUND", "message": "...", "details": [...]}}
"""
import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger("plansmart")


class AppError(Exception):
    status_code = 500
    code = "INTERNAL_ERROR"

    def __init__(self, message: str, code: str | None = None, details=None, headers: dict | None = None):
        super().__init__(message)
        self.message = message
        self.code = code or self.code
        self.details = details
        self.headers = headers


class UnauthorizedError(AppError):
    status_code = 401
    code = "UNAUTHORIZED"


class ForbiddenError(AppError):
    status_code = 403
    code = "FORBIDDEN"


class NotFoundError(AppError):
    status_code = 404
    code = "NOT_FOUND"


class ConflictError(AppError):
    status_code = 409
    code = "CONFLICT"


class BusinessRuleError(AppError):
    """A valid request that breaks a business rule (e.g. no available study hours)."""

    status_code = 422
    code = "BUSINESS_RULE_VIOLATION"


class AIServiceUnavailableError(AppError):
    status_code = 503
    code = "AI_SERVICE_UNAVAILABLE"

    def __init__(self, message: str, retry_after: int = 30):
        super().__init__(message, headers={"Retry-After": str(retry_after)})


class AIConfigurationError(AppError):
    """Missing/invalid AI key, unknown model or provider not configured."""

    status_code = 503
    code = "AI_NOT_CONFIGURED"


class AIRateLimitedError(AppError):
    status_code = 429
    code = "AI_RATE_LIMITED"

    def __init__(self, message: str, retry_after: int = 60, code: str | None = None):
        super().__init__(message, code=code, headers={"Retry-After": str(retry_after)})


class AIInvalidResponseError(AppError):
    """The AI answered, but the answer failed validation and was rejected."""

    status_code = 502
    code = "AI_INVALID_RESPONSE"


def _body(code: str, message: str, details=None) -> dict:
    return {"error": {"code": code, "message": message, "details": details}}


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def app_error(_: Request, exc: AppError):
        return JSONResponse(_body(exc.code, exc.message, exc.details), status_code=exc.status_code, headers=exc.headers)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_: Request, exc: RequestValidationError):
        details = [
            {"field": ".".join(str(p) for p in e["loc"] if p not in ("body", "query", "path")), "message": e["msg"]}
            for e in exc.errors()
        ]
        return JSONResponse(_body("VALIDATION_ERROR", "The request contains invalid data.", details), status_code=422)

    @app.exception_handler(StarletteHTTPException)
    async def http_error(_: Request, exc: StarletteHTTPException):
        codes = {401: "UNAUTHORIZED", 403: "FORBIDDEN", 404: "NOT_FOUND", 405: "METHOD_NOT_ALLOWED"}
        return JSONResponse(
            _body(codes.get(exc.status_code, "HTTP_ERROR"), str(exc.detail)),
            status_code=exc.status_code,
            headers=getattr(exc, "headers", None),
        )

    @app.exception_handler(SQLAlchemyError)
    async def database_error(_: Request, exc: SQLAlchemyError):
        logger.exception("Database error: %s", exc)
        return JSONResponse(_body("DATABASE_ERROR", "A database error occurred. Please try again."), status_code=500)

    @app.exception_handler(Exception)
    async def unhandled_error(_: Request, exc: Exception):
        logger.exception("Unhandled error: %s", exc)
        return JSONResponse(_body("INTERNAL_ERROR", "An unexpected error occurred."), status_code=500)
