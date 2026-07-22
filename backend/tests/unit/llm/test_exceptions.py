import pytest
from app.llm.exceptions import (
    LLMAuthenticationError,
    LLMConfigurationError,
    LLMError,
    LLMProviderError,
    LLMRateLimitError,
    LLMResponseValidationError,
    LLMTimeoutError,
)


@pytest.mark.parametrize(
    "exception_class, expected_code, expected_retryable",
    [
        (LLMError, "LLM_ERROR", False),
        (LLMConfigurationError, "LLM_CONFIGURATION_ERROR", False),
        (LLMAuthenticationError, "LLM_AUTHENTICATION_ERROR", False),
        (LLMRateLimitError, "LLM_RATE_LIMIT_ERROR", True),
        (LLMTimeoutError, "LLM_TIMEOUT_ERROR", True),
        (LLMProviderError, "LLM_PROVIDER_ERROR", False),
        (LLMResponseValidationError, "LLM_RESPONSE_VALIDATION_ERROR", False),
    ],
)
def test_exception_basics(
    exception_class: type[LLMError], expected_code: str, expected_retryable: bool
) -> None:
    exc = exception_class("test message")
    assert isinstance(exc, Exception)
    assert isinstance(exc, LLMError)
    assert exc.code == expected_code
    assert exc.retryable == expected_retryable
    assert exc.message == "test message"
    assert str(exc) == "test message"


def test_llm_provider_error_default_retryable_false() -> None:
    exc = LLMProviderError("test provider error")
    assert exc.retryable is False


def test_llm_provider_error_retryable_true() -> None:
    exc = LLMProviderError("test provider error", retryable=True)
    assert exc.retryable is True
