from app.core.errors import CodedError


class TestCodedError:
    def test_message_preserved(self) -> None:
        error = CodedError("something failed")
        assert error.message == "something failed"
        assert str(error) == "something failed"

    def test_class_defaults_used_when_retryable_not_given(self) -> None:
        class CustomError(CodedError):
            code = "CUSTOM_ERROR"
            retryable = True

        error = CustomError("boom")
        assert error.code == "CUSTOM_ERROR"
        assert error.retryable is True

    def test_retryable_can_be_overridden_per_instance(self) -> None:
        error = CodedError("boom", retryable=True)
        assert error.retryable is True
        assert CodedError.retryable is False
