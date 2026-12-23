from app.schemas.error import ErrorResponse

ERROR_RESPONSES = {
    404: {
        "model": ErrorResponse,
        "description": "Device not found",
    },
    409: {
        "model": ErrorResponse,
        "description": "Hostname or management IP already exists",
    },
    422: {
        "model": ErrorResponse,
        "description": "Request or domain validation failed",
    },
    500: {
        "model": ErrorResponse,
        "description": "Internal server error",
    },
    503: {
        "model": ErrorResponse,
        "description": "Database unavailable",
    },
}


def error_responses(*status_codes: int) -> dict:
    return {code: ERROR_RESPONSES[code].copy() for code in status_codes}
