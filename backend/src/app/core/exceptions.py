from typing import Any


class ApplicationError(Exception):
    """Base exception for controlled application errors."""

    status_code: int = 500
    code: str = "APPLICATION_ERROR"
    default_message: str = "An application error occurred."

    def __init__(
        self,
        message: str | None = None,
        *,
        details: Any | None = None,
    ) -> None:
        self.message = message or self.default_message
        self.details = details
        super().__init__(self.message)


class ResourceNotFoundError(ApplicationError):
    status_code = 404
    code = "RESOURCE_NOT_FOUND"
    default_message = "Requested resource was not found."


class ConflictError(ApplicationError):
    status_code = 409
    code = "RESOURCE_CONFLICT"
    default_message = "The requested operation conflicts with the current resource state."


class BusinessRuleError(ApplicationError):
    status_code = 422
    code = "BUSINESS_RULE_VIOLATION"
    default_message = "A business rule prevented the operation."


class ExternalServiceError(ApplicationError):
    status_code = 503
    code = "EXTERNAL_SERVICE_UNAVAILABLE"
    default_message = "An external service is currently unavailable."
