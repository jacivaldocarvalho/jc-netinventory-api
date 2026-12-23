from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.core.exceptions import (
    DeviceConflictError,
    DeviceNotFoundError,
    DeviceValidationError,
)


async def device_not_found_handler(
    request: Request,
    exc: DeviceNotFoundError,
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={"detail": str(exc)},
    )


async def device_conflict_handler(
    request: Request,
    exc: DeviceConflictError,
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={"detail": str(exc)},
    )


async def device_validation_handler(
    request: Request,
    exc: DeviceValidationError,
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={"detail": str(exc)},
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
