import logging
from secrets import compare_digest
from typing import Annotated

from fastapi import Depends, Security
from fastapi.security import APIKeyHeader

from app.core.config import Settings, get_settings
from app.core.exceptions import ApplicationError

logger = logging.getLogger("app.security")

API_KEY_HEADER_NAME = "X-API-Key"

api_key_header = APIKeyHeader(name=API_KEY_HEADER_NAME, auto_error=False)


class AuthenticationError(ApplicationError):
    status_code = 401
    code = "AUTHENTICATION_FAILED"
    default_message = "A valid API key is required."


def require_api_key(
    settings: Annotated[Settings, Depends(get_settings)],
    provided_key: Annotated[str | None, Security(api_key_header)] = None,
) -> None:
    """Reject requests that do not carry the configured API key."""

    expected_key = settings.api_key

    if expected_key is None:
        logger.warning(
            "api_key_not_configured",
            extra={"app_env": settings.app_env},
        )
        return

    if provided_key is None or not compare_digest(
        provided_key,
        expected_key.get_secret_value(),
    ):
        raise AuthenticationError()
