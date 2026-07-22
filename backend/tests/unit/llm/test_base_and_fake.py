import pytest
from app.llm.base import BaseLLMProvider
from app.llm.context import LLMContext
from app.llm.exceptions import LLMError, LLMRateLimitError, LLMResponseValidationError
from app.llm.messages import LLMMessage, LLMRole
from app.llm.models import LLMRequest, LLMResponse
from pydantic import BaseModel

from ._fake_provider import FakeLLMCall, FakeLLMProvider


class ExampleOutput(BaseModel):
    value: str


class WrongOutput(BaseModel):
    other: int


class TestBaseLLMProvider:
    def test_cannot_instantiate_directly(self) -> None:
        with pytest.raises(TypeError):
            BaseLLMProvider()

    def test_abstract_methods(self) -> None:
        assert BaseLLMProvider.__abstractmethods__ == {
            "provider_name",
            "generate_structured",
        }


class TestFakeLLMProvider:
    def test_is_base_provider_instance(self) -> None:
        provider = FakeLLMProvider(output=ExampleOutput(value="test"))
        assert isinstance(provider, BaseLLMProvider)

    def test_provider_name(self) -> None:
        provider = FakeLLMProvider(output=ExampleOutput(value="test"), provider_name="custom-fake")
        assert provider.provider_name == "custom-fake"

    @pytest.mark.asyncio
    async def test_successful_generate_structured(self) -> None:
        output = ExampleOutput(value="test-output")
        provider = FakeLLMProvider(
            output=output, provider_name="test-provider", model_name="test-model"
        )
        request = LLMRequest(messages=(LLMMessage(role=LLMRole.user, content="test"),))
        context = LLMContext(request_id="test-request-id")

        response = await provider.generate_structured(
            request=request, output_model=ExampleOutput, context=context
        )

        assert isinstance(response, LLMResponse)
        assert response.output == output
        assert response.meta.request_id == "test-request-id"
        assert response.meta.provider == "test-provider"
        assert response.meta.model == "test-model"
        assert response.meta.duration_ms == 0.0
        assert response.meta.usage.input_tokens == 0
        assert response.meta.usage.output_tokens == 0
        assert response.meta.usage.total_tokens == 0
        assert len(provider.calls) == 1
        assert isinstance(provider.calls[0], FakeLLMCall)
        assert provider.calls[0].request == request
        assert provider.calls[0].output_model is ExampleOutput
        assert provider.calls[0].context == context

    @pytest.mark.asyncio
    async def test_error_raises_and_captures_call(self) -> None:
        error = LLMRateLimitError("rate limited")
        provider = FakeLLMProvider(output=ExampleOutput(value="test"), error=error)
        request = LLMRequest(messages=(LLMMessage(role=LLMRole.user, content="test"),))
        context = LLMContext(request_id="test-request-id")

        with pytest.raises(LLMError) as exc_info:
            await provider.generate_structured(
                request=request, output_model=ExampleOutput, context=context
            )

        assert exc_info.value is error
        assert len(provider.calls) == 1

    @pytest.mark.asyncio
    async def test_wrong_output_type_raises_validation_error(self) -> None:
        wrong_output = WrongOutput(other=42)
        provider = FakeLLMProvider(output=wrong_output)
        request = LLMRequest(messages=(LLMMessage(role=LLMRole.user, content="test"),))
        context = LLMContext(request_id="test-request-id")

        with pytest.raises(LLMResponseValidationError):
            await provider.generate_structured(
                request=request, output_model=ExampleOutput, context=context
            )

        assert len(provider.calls) == 1
