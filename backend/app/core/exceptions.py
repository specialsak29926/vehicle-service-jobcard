from fastapi import HTTPException
from typing import Optional


class AppException(HTTPException):
    """Base application exception."""

    def __init__(
        self,
        status_code: int,
        detail: str,
        error_code: Optional[str] = None,
    ):
        super().__init__(status_code=status_code, detail=detail)
        self.error_code = error_code or "APP_ERROR"


class NotFoundError(AppException):
    """Resource not found error."""

    def __init__(self, resource: str, resource_id: Optional[str] = None):
        detail = f"{resource} not found"
        if resource_id:
            detail = f"{resource} with id '{resource_id}' not found"
        super().__init__(404, detail, "NOT_FOUND")


class UnauthorizedError(AppException):
    """Authentication error."""

    def __init__(self, detail: str = "Not authenticated"):
        super().__init__(401, detail, "UNAUTHORIZED")


class ForbiddenError(AppException):
    """Authorization error."""

    def __init__(self, detail: str = "Not authorized to perform this action"):
        super().__init__(403, detail, "FORBIDDEN")


class ValidationError(AppException):
    """Validation error."""

    def __init__(self, detail: str):
        super().__init__(422, detail, "VALIDATION_ERROR")


class ConflictError(AppException):
    """Resource conflict error."""

    def __init__(self, detail: str):
        super().__init__(409, detail, "CONFLICT")


class RateLimitError(AppException):
    """Rate limit exceeded error."""

    def __init__(self, detail: str = "Too many requests"):
        super().__init__(429, detail, "RATE_LIMIT_EXCEEDED")


class ExternalServiceError(AppException):
    """External service error."""

    def __init__(self, service: str, detail: str):
        super().__init__(502, f"{service}: {detail}", "EXTERNAL_SERVICE_ERROR")
