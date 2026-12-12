"""
Domain-level exception hierarchy.

Services and repositories raise these instead of raw HTTPException so the
business logic stays framework-agnostic. The global exception handlers in
app.middleware.exception_handlers translate them into consistent JSON
error responses.
"""
from typing import Any, Optional


class AppException(Exception):
    """Base class for all application (non-framework) exceptions."""

    status_code: int = 500
    error_code: str = "internal_error"
    message: str = "An unexpected error occurred."

    def __init__(
        self,
        message: Optional[str] = None,
        *,
        error_code: Optional[str] = None,
        details: Optional[Any] = None,
    ):
        self.message = message or self.message
        self.error_code = error_code or self.error_code
        self.details = details
        super().__init__(self.message)


class NotFoundException(AppException):
    status_code = 404
    error_code = "not_found"
    message = "The requested resource was not found."


class AlreadyExistsException(AppException):
    status_code = 409
    error_code = "already_exists"
    message = "The resource already exists."


class ValidationException(AppException):
    status_code = 422
    error_code = "validation_error"
    message = "Validation failed."


class UnauthorizedException(AppException):
    status_code = 401
    error_code = "unauthorized"
    message = "Authentication credentials are missing or invalid."


class ForbiddenException(AppException):
    status_code = 403
    error_code = "forbidden"
    message = "You do not have permission to perform this action."


class BadRequestException(AppException):
    status_code = 400
    error_code = "bad_request"
    message = "The request could not be processed."


class RateLimitExceededException(AppException):
    status_code = 429
    error_code = "rate_limit_exceeded"
    message = "Too many requests. Please slow down."


class ExternalServiceException(AppException):
    status_code = 502
    error_code = "external_service_error"
    message = "An upstream service failed to respond correctly."


class FileTooLargeException(AppException):
    status_code = 413
    error_code = "file_too_large"
    message = "Uploaded file exceeds the maximum allowed size."


class UnsupportedFileTypeException(AppException):
    status_code = 415
    error_code = "unsupported_file_type"
    message = "Uploaded file type is not supported."


class ProcessingFailedException(AppException):
    status_code = 422
    error_code = "processing_failed"
    message = "The requested processing job could not be completed."
