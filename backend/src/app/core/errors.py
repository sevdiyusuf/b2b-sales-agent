class CodedError(Exception):
    """Base for infrastructure errors carrying a stable code and retryability flag."""

    code: str = "ERROR"
    retryable: bool = False

    def __init__(self, message: str, *, retryable: bool | None = None) -> None:
        super().__init__(message)
        self.message = message

        if retryable is not None:
            self.retryable = retryable
