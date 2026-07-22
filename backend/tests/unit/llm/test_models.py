import pytest
from app.llm.messages import LLMMessage, LLMRole
from app.llm.models import LLMRequest, LLMResponse, LLMResponseMeta, LLMUsage
from pydantic import BaseModel, ValidationError


class ExampleOutput(BaseModel):
    value: str


class TestLLMRequest:
    def test_tuple_messages_accepted(self) -> None:
        msg = LLMMessage(role=LLMRole.user, content="Hello")
        req = LLMRequest(messages=(msg,))
        assert len(req.messages) == 1
        assert req.messages[0].content == "Hello"

    def test_list_messages_converted_to_tuple(self) -> None:
        msg1 = LLMMessage(role=LLMRole.user, content="Hello")
        msg2 = LLMMessage(role=LLMRole.assistant, content="Hi")
        req = LLMRequest(messages=[msg1, msg2])
        assert isinstance(req.messages, tuple)
        assert len(req.messages) == 2

    def test_empty_messages_rejected(self) -> None:
        with pytest.raises(ValidationError):
            LLMRequest(messages=())

    def test_frozen_fields_cannot_be_modified(self) -> None:
        msg = LLMMessage(role=LLMRole.user, content="Hello")
        req = LLMRequest(messages=(msg,))
        with pytest.raises(ValidationError):
            req.messages = (LLMMessage(role=LLMRole.user, content="New"),)


class TestLLMUsage:
    def test_valid_token_values_accepted(self) -> None:
        usage = LLMUsage(input_tokens=10, output_tokens=5, total_tokens=15)
        assert usage.input_tokens == 10
        assert usage.output_tokens == 5
        assert usage.total_tokens == 15

    def test_all_zero_accepted(self) -> None:
        usage = LLMUsage(input_tokens=0, output_tokens=0, total_tokens=0)
        assert usage.input_tokens == 0
        assert usage.output_tokens == 0
        assert usage.total_tokens == 0

    @pytest.mark.parametrize(
        "input_tokens,output_tokens,total_tokens",
        [
            (-1, 0, 0),
            (0, -1, 0),
            (0, 0, -1),
        ],
    )
    def test_negative_token_values_rejected(
        self,
        input_tokens: int,
        output_tokens: int,
        total_tokens: int,
    ) -> None:
        with pytest.raises(ValidationError):
            LLMUsage(
                input_tokens=input_tokens, output_tokens=output_tokens, total_tokens=total_tokens
            )

    def test_total_mismatch_rejected(self) -> None:
        with pytest.raises(ValidationError):
            LLMUsage(input_tokens=10, output_tokens=5, total_tokens=14)

    def test_frozen_fields_cannot_be_modified(self) -> None:
        usage = LLMUsage(input_tokens=10, output_tokens=5, total_tokens=15)
        with pytest.raises(ValidationError):
            usage.input_tokens = 20


class TestLLMResponseMeta:
    def test_fields_preserved(self) -> None:
        usage = LLMUsage(input_tokens=10, output_tokens=5, total_tokens=15)
        meta = LLMResponseMeta(
            request_id="test-id",
            provider="test-provider",
            model="test-model",
            duration_ms=123.45,
            usage=usage,
        )
        assert meta.request_id == "test-id"
        assert meta.provider == "test-provider"
        assert meta.model == "test-model"
        assert meta.duration_ms == 123.45
        assert meta.usage == usage

    def test_provider_and_model_stripped(self) -> None:
        usage = LLMUsage(input_tokens=0, output_tokens=0, total_tokens=0)
        meta = LLMResponseMeta(
            request_id="test-id",
            provider="  test-provider  ",
            model="  test-model  ",
            duration_ms=0.0,
            usage=usage,
        )
        assert meta.provider == "test-provider"
        assert meta.model == "test-model"

    def test_empty_provider_rejected(self) -> None:
        usage = LLMUsage(input_tokens=0, output_tokens=0, total_tokens=0)
        with pytest.raises(ValidationError):
            LLMResponseMeta(
                request_id="test-id",
                provider="",
                model="test-model",
                duration_ms=0.0,
                usage=usage,
            )

    def test_whitespace_provider_rejected(self) -> None:
        usage = LLMUsage(input_tokens=0, output_tokens=0, total_tokens=0)
        with pytest.raises(ValidationError):
            LLMResponseMeta(
                request_id="test-id",
                provider="   ",
                model="test-model",
                duration_ms=0.0,
                usage=usage,
            )

    def test_empty_model_rejected(self) -> None:
        usage = LLMUsage(input_tokens=0, output_tokens=0, total_tokens=0)
        with pytest.raises(ValidationError):
            LLMResponseMeta(
                request_id="test-id",
                provider="test-provider",
                model="",
                duration_ms=0.0,
                usage=usage,
            )

    def test_whitespace_model_rejected(self) -> None:
        usage = LLMUsage(input_tokens=0, output_tokens=0, total_tokens=0)
        with pytest.raises(ValidationError):
            LLMResponseMeta(
                request_id="test-id",
                provider="test-provider",
                model="   ",
                duration_ms=0.0,
                usage=usage,
            )

    def test_negative_duration_rejected(self) -> None:
        usage = LLMUsage(input_tokens=0, output_tokens=0, total_tokens=0)
        with pytest.raises(ValidationError):
            LLMResponseMeta(
                request_id="test-id",
                provider="test-provider",
                model="test-model",
                duration_ms=-1.0,
                usage=usage,
            )

    def test_frozen_fields_cannot_be_modified(self) -> None:
        usage = LLMUsage(input_tokens=0, output_tokens=0, total_tokens=0)
        meta = LLMResponseMeta(
            request_id="test-id",
            provider="test-provider",
            model="test-model",
            duration_ms=0.0,
            usage=usage,
        )
        with pytest.raises(ValidationError):
            meta.duration_ms = 100.0


class TestLLMResponse:
    def test_output_and_meta_preserved(self) -> None:
        output = ExampleOutput(value="test")
        usage = LLMUsage(input_tokens=0, output_tokens=0, total_tokens=0)
        meta = LLMResponseMeta(
            request_id="test-id",
            provider="test-provider",
            model="test-model",
            duration_ms=0.0,
            usage=usage,
        )
        response = LLMResponse[ExampleOutput](output=output, meta=meta)
        assert response.output.value == "test"
        assert response.meta == meta

    def test_frozen_fields_cannot_be_modified(self) -> None:
        output = ExampleOutput(value="test")
        usage = LLMUsage(input_tokens=0, output_tokens=0, total_tokens=0)
        meta = LLMResponseMeta(
            request_id="test-id",
            provider="test-provider",
            model="test-model",
            duration_ms=0.0,
            usage=usage,
        )
        response = LLMResponse[ExampleOutput](output=output, meta=meta)
        with pytest.raises(ValidationError):
            response.output = ExampleOutput(value="new")
