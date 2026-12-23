import logging

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError, SQLAlchemyError
from starlette.exceptions import HTTPException

from app.core.exceptions import (
    DeviceConflictError,
    DeviceNotFoundError,
    DeviceValidationError,
)
from app.schemas.error import (
    ErrorContent,
    ErrorDetail,
    ErrorResponse,
)

logger = logging.getLogger(__name__)

HTTP_ERROR_CODES = {
    400: "BAD_REQUEST",
    401: "UNAUTHORIZED",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    405: "METHOD_NOT_ALLOWED",
    409: "CONFLICT",
    422: "VALIDATION_ERROR",
    429: "TOO_MANY_REQUESTS",
    500: "INTERNAL_SERVER_ERROR",
    503: "SERVICE_UNAVAILABLE",
}


def build_error_response(
    status_code: int,
    code: str,
    message: str,
    details: list[ErrorDetail] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    response = ErrorResponse(
        error=ErrorContent(
            code=code,
            message=message,
            details=details or [],
        )
    )

    return JSONResponse(
        status_code=status_code,
        content=response.model_dump(mode="json"),
        headers=headers,
    )


async def device_not_found_handler(
    request: Request,
    exc: DeviceNotFoundError,
) -> JSONResponse:
    return build_error_response(
        status_code=status.HTTP_404_NOT_FOUND,
        code="DEVICE_NOT_FOUND",
        message=str(exc),
    )


async def device_conflict_handler(
    request: Request,
    exc: DeviceConflictError,
) -> JSONResponse:
    return build_error_response(
        status_code=status.HTTP_409_CONFLICT,
        code="DEVICE_CONFLICT",
        message=str(exc),
    )


async def device_validation_handler(
    request: Request,
    exc: DeviceValidationError,
) -> JSONResponse:
    return build_error_response(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        code="VALIDATION_ERROR",
        message=str(exc),
    )


async def request_validation_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    details = [
        ErrorDetail(
            field=".".join(str(part) for part in error["loc"]),
            message=error["msg"],
            type=error["type"],
        )
        for error in exc.errors()
    ]

    return build_error_response(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        code="VALIDATION_ERROR",
        message="Request validation failed",
        details=details,
    )


async def http_exception_handler(
    request: Request,
    exc: HTTPException,
) -> JSONResponse:
    return build_error_response(
        status_code=exc.status_code,
        code=HTTP_ERROR_CODES.get(exc.status_code, "HTTP_ERROR"),
        message=str(exc.detail),
        headers=exc.headers,
    )


async def database_unavailable_handler(
    request: Request,
    exc: OperationalError,
) -> JSONResponse:
    logger.error(
        "Database operation failed: %s",
        type(exc).__name__,
    )

    return build_error_response(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        code="SERVICE_UNAVAILABLE",
        message="Database unavailable",
    )


async def database_error_handler(
    request: Request,
    exc: SQLAlchemyError,
) -> JSONResponse:
    logger.error(
        "Database error: %s",
        type(exc).__name__,
    )

    return build_error_response(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        code="INTERNAL_SERVER_ERROR",
        message="Internal server error",
    )


async def unexpected_error_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    logger.error(
        "Unexpected application error: %s",
        type(exc).__name__,
    )

    return build_error_response(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        code="INTERNAL_SERVER_ERROR",
        message="Internal server error",
    )


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(
        DeviceNotFoundError,
        device_not_found_handler,
    )

    app.add_exception_handler(
        DeviceConflictError,
        device_conflict_handler,
    )

    app.add_exception_handler(
        DeviceValidationError,
        device_validation_handler,
    )

    app.add_exception_handler(
        RequestValidationError,
        request_validation_handler,
    )

    app.add_exception_handler(
        HTTPException,
        http_exception_handler,
    )
    app.add_exception_handler(
        OperationalError,
        database_unavailable_handler,
    )

    app.add_exception_handler(
        SQLAlchemyError,
        database_error_handler,
    )

    app.add_exception_handler(
        Exception,
        unexpected_error_handler,
    )
