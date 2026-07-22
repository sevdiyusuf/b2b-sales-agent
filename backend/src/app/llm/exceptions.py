class LLMError(Exception):
    code: str = "LLM_ERROR"
    retryable: bool = False

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class LLMConfigurationError(LLMError):
    code: str = "LLM_CONFIGURATION_ERROR"
    retryable: bool = False


class LLMAuthenticationError(LLMError):
    code: str = "LLM_AUTHENTICATION_ERROR"
    retryable: bool = False


class LLMRateLimitError(LLMError):
    code: str = "LLM_RATE_LIMIT_ERROR"
    retryable: bool = True


class LLMTimeoutError(LLMError):
    code: str = "LLM_TIMEOUT_ERROR"
    retryable: bool = True


class LLMProviderError(LLMError):
    code: str = "LLM_PROVIDER_ERROR"

    def __init__(self, message: str, retryable: bool = False) -> None:
        super().__init__(message)
        self.retryable = retryable


class LLMResponseValidationError(LLMError):
    code: str = "LLM_RESPONSE_VALIDATION_ERROR"
    retryable: bool = False
