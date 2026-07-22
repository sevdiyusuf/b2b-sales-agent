class EmbeddingError(Exception):
    code: str = "EMBEDDING_ERROR"
    retryable: bool = False

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class EmbeddingConfigurationError(EmbeddingError):
    code: str = "EMBEDDING_CONFIGURATION_ERROR"
    retryable: bool = False


class EmbeddingAuthenticationError(EmbeddingError):
    code: str = "EMBEDDING_AUTHENTICATION_ERROR"
    retryable: bool = False


class EmbeddingRateLimitError(EmbeddingError):
    code: str = "EMBEDDING_RATE_LIMIT_ERROR"
    retryable: bool = True


class EmbeddingTimeoutError(EmbeddingError):
    code: str = "EMBEDDING_TIMEOUT_ERROR"
    retryable: bool = True


class EmbeddingProviderError(EmbeddingError):
    code: str = "EMBEDDING_PROVIDER_ERROR"

    def __init__(self, message: str, retryable: bool = False) -> None:
        super().__init__(message)
        self.retryable = retryable


class EmbeddingResponseValidationError(EmbeddingError):
    code: str = "EMBEDDING_RESPONSE_VALIDATION_ERROR"
    retryable: bool = False
