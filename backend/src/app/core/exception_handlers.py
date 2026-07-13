import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.config import Settings
from app.core.exceptions import ApplicationError

logger = logging.getLogger("app.exception")


def get_request_id(request: Request) -> str:
    return getattr(request.state, "request_id", "unknown")


def error_payload(
    *,
    request: Request,
    code: str,
    message: str,
    details: Any | None = None,
) -> dict[str, Any]:
    return {
        "error": {
            "code": code,
            "message": message,
            "details": details,
        },
        "meta": {
            "request_id": get_request_id(request),
        },
    }


def register_exception_handlers(
    app: FastAPI,
    settings: Settings,
) -> None:
    @app.exception_handler(ApplicationError)
    async def application_error_handler(
        request: Request,
        exception: ApplicationError,
    ) -> JSONResponse:
        logger.warning(
            "application_error",
            extra={
                "request_id": get_request_id(request),
                "error_code": exception.code,
                "status_code": exception.status_code,
                "path": request.url.path,
            },
        )

        return JSONResponse(
            status_code=exception.status_code,
            content=error_payload(
                request=request,
                code=exception.code,
                message=exception.message,
                details=exception.details,
            ),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        request: Request,
        exception: RequestValidationError,
    ) -> JSONResponse:
        details = [
            {
                "location": list(error["loc"]),
                "message": error["msg"],
                "type": error["type"],
            }
            for error in exception.errors()
        ]

        return JSONResponse(
            status_code=422,
            content=error_payload(
                request=request,
                code="REQUEST_VALIDATION_ERROR",
                message="The request data is invalid.",
                details=details,
            ),
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_error_handler(
        request: Request,
        exception: StarletteHTTPException,
    ) -> JSONResponse:
        if exception.status_code == 404:
            code = "ROUTE_NOT_FOUND"
            message = "The requested API route was not found."
        else:
            code = f"HTTP_{exception.status_code}"
            message = str(exception.detail)

        return JSONResponse(
            status_code=exception.status_code,
            content=error_payload(
                request=request,
                code=code,
                message=message,
            ),
            headers=exception.headers,
        )

    @app.exception_handler(Exception)
    async def unexpected_error_handler(
        request: Request,
        exception: Exception,
    ) -> JSONResponse:
        logger.exception(
            "unexpected_error",
            extra={
                "request_id": get_request_id(request),
                "path": request.url.path,
                "exception_type": type(exception).__name__,
            },
        )

        message = (
            str(exception)
            if settings.app_debug
            else "An unexpected internal server error occurred."
        )

        return JSONResponse(
            status_code=500,
            content=error_payload(
                request=request,
                code="INTERNAL_SERVER_ERROR",
                message=message,
            ),
        )
