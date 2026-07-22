from types import SimpleNamespace
from typing import cast
from unittest.mock import AsyncMock

import httpx
import pytest
from app.llm.context import LLMContext
from app.llm.exceptions import (
    LLMAuthenticationError,
    LLMConfigurationError,
    LLMError,
    LLMProviderError,
    LLMRateLimitError,
    LLMResponseValidationError,
    LLMTimeoutError,
)
from app.llm.messages import LLMMessage, LLMRole
from app.llm.models import LLMRequest
from app.llm.providers import OllamaLLMProvider, OpenAILLMProvider
from ollama import AsyncClient, RequestError, ResponseError
from pydantic import BaseModel, ValidationError


class ExampleOutput(BaseModel):
    value: str


class DifferentOutput(BaseModel):
    other: int


def make_request(
    *,
    system_content: str = "System instructions",
    user_content: str = "User secret marker",
) -> LLMRequest:
    return LLMRequest(
        messages=(
            LLMMessage(role=LLMRole.system, content=system_content),
            LLMMessage(role=LLMRole.user, content=user_content),
        )
    )


def make_context() -> LLMContext:
    return LLMContext(request_id="req-123")


def make_ollama_response(
    *,
    content: str | None,
    model: str | None = "llama3.1:8b",
    prompt_eval_count: int = 12,
    eval_count: int = 4,
) -> SimpleNamespace:
    response = SimpleNamespace()
    if content is not None:
        response.message = SimpleNamespace(content=content)
    if model is not None:
        response.model = model
    if prompt_eval_count is not None:
        response.prompt_eval_count = prompt_eval_count
    if eval_count is not None:
        response.eval_count = eval_count
    return response


def make_provider(
    *,
    chat_result: object | None = None,
    chat_side_effect: BaseException | None = None,
    model: str = "  llama3.1:8b  ",
) -> tuple[OllamaLLMProvider, AsyncMock]:
    chat_mock = AsyncMock()
    if chat_side_effect is not None:
        chat_mock.side_effect = chat_side_effect
    else:
        chat_mock.return_value = chat_result

    close_mock = AsyncMock()
    fake_client = SimpleNamespace(chat=chat_mock, close=close_mock)
    provider = OllamaLLMProvider(
        client=cast(AsyncClient, fake_client),
        model=model,
    )
    return provider, chat_mock


def make_httpx_request() -> httpx.Request:
    return httpx.Request("POST", "http://localhost:11434/api/chat")


def make_ollama_response_error(status_code: int) -> ResponseError:
    return ResponseError(
        error="sdk-error-secret-marker",
        status_code=status_code,
    )


def make_ollama_request_error() -> RequestError:
    return RequestError("sdk-request-secret-marker")


def make_pydantic_validation_error() -> ValidationError:
    try:
        ExampleOutput.model_validate({})
    except ValidationError as exc:
        return exc
    raise AssertionError("Expected a ValidationError instance.")


class TestOllamaLLMProviderConstructor:
    def test_provider_name_is_ollama(self) -> None:
        provider, _ = make_provider(
            chat_result=make_ollama_response(content=ExampleOutput(value="ok").model_dump_json())
        )

        assert provider.provider_name == "ollama"

    def test_empty_model_raises_configuration_error(self) -> None:
        fake_client = cast(AsyncClient, SimpleNamespace(chat=AsyncMock(), close=AsyncMock()))

        with pytest.raises(LLMConfigurationError) as exc_info:
            OllamaLLMProvider(client=fake_client, model="")

        assert exc_info.value.code == "LLM_CONFIGURATION_ERROR"
        assert str(exc_info.value) == "Ollama model cannot be empty."

    def test_whitespace_model_raises_configuration_error(self) -> None:
        fake_client = cast(AsyncClient, SimpleNamespace(chat=AsyncMock(), close=AsyncMock()))

        with pytest.raises(LLMConfigurationError) as exc_info:
            OllamaLLMProvider(client=fake_client, model="   ")

        assert exc_info.value.code == "LLM_CONFIGURATION_ERROR"


class TestOllamaLLMProviderSuccess:
    @pytest.mark.asyncio
    async def test_successful_structured_output_mapping(self) -> None:
        output = ExampleOutput(value="structured result")
        provider, chat_mock = make_provider(
            chat_result=make_ollama_response(
                content=output.model_dump_json(),
                model="  llama3.1:8b  ",
                prompt_eval_count=12,
                eval_count=4,
            )
        )
        request = make_request()
        request_snapshot = request.model_dump(mode="python")
        context = make_context()

        response = await provider.generate_structured(
            request=request,
            output_model=ExampleOutput,
            context=context,
        )

        chat_mock.assert_awaited_once_with(
            model="llama3.1:8b",
            messages=[
                {"role": "system", "content": "System instructions"},
                {"role": "user", "content": "User secret marker"},
            ],
            stream=False,
            format=ExampleOutput.model_json_schema(),
            options={"temperature": 0},
        )
        assert isinstance(response.output, ExampleOutput)
        assert response.output.value == "structured result"
        assert response.meta.request_id == "req-123"
        assert response.meta.provider == "ollama"
        assert response.meta.model == "llama3.1:8b"
        assert response.meta.usage.input_tokens == 12
        assert response.meta.usage.output_tokens == 4
        assert response.meta.usage.total_tokens == 16
        assert response.meta.duration_ms >= 0
        assert request.model_dump(mode="python") == request_snapshot

    @pytest.mark.asyncio
    @pytest.mark.parametrize("response_model", [None, "", "   "])
    async def test_response_model_falls_back_to_constructor_model(
        self,
        response_model: str | None,
    ) -> None:
        provider, _ = make_provider(
            chat_result=make_ollama_response(
                content=ExampleOutput(value="done").model_dump_json(),
                model=response_model,
            )
        )

        response = await provider.generate_structured(
            request=make_request(),
            output_model=ExampleOutput,
            context=make_context(),
        )

        assert response.meta.model == "llama3.1:8b"

    @pytest.mark.asyncio
    async def test_valid_response_model_is_stripped(self) -> None:
        provider, _ = make_provider(
            chat_result=make_ollama_response(
                content=ExampleOutput(value="done").model_dump_json(),
                model="  llama3.2:latest  ",
            )
        )

        response = await provider.generate_structured(
            request=make_request(),
            output_model=ExampleOutput,
            context=make_context(),
        )

        assert response.meta.model == "llama3.2:latest"

    @pytest.mark.asyncio
    async def test_json_with_whitespace_parsed_successfully(self) -> None:
        output = ExampleOutput(value="parsed ok")
        provider, _ = make_provider(
            chat_result=make_ollama_response(
                content=f"  \n  {output.model_dump_json()}  \n  ",
            )
        )

        response = await provider.generate_structured(
            request=make_request(),
            output_model=ExampleOutput,
            context=make_context(),
        )

        assert isinstance(response.output, ExampleOutput)
        assert response.output.value == "parsed ok"


class TestOllamaLLMProviderOutputValidation:
    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "response",
        [
            make_ollama_response(content=None),
            SimpleNamespace(model="llama3.1:8b", prompt_eval_count=12, eval_count=4),
            make_ollama_response(content=""),
            make_ollama_response(content="   "),
            make_ollama_response(content="not json"),
            make_ollama_response(content='{"wrong": "field"}'),
        ],
    )
    async def test_invalid_content_raises_response_validation_error(
        self,
        response: object,
    ) -> None:
        provider, _ = make_provider(chat_result=response)
        request = make_request(user_content="user-secret-marker")

        with pytest.raises(LLMResponseValidationError) as exc_info:
            await provider.generate_structured(
                request=request,
                output_model=ExampleOutput,
                context=make_context(),
            )

        assert exc_info.value.code == "LLM_RESPONSE_VALIDATION_ERROR"
        assert exc_info.value.retryable is False
        assert str(exc_info.value) == "Ollama did not return valid structured output."
        assert "user-secret-marker" not in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_pydantic_validation_error_maps_to_response_validation_error(
        self,
    ) -> None:
        provider, _ = make_provider(chat_side_effect=make_pydantic_validation_error())

        with pytest.raises(LLMResponseValidationError) as exc_info:
            await provider.generate_structured(
                request=make_request(),
                output_model=ExampleOutput,
                context=make_context(),
            )

        assert exc_info.value.code == "LLM_RESPONSE_VALIDATION_ERROR"
        assert isinstance(exc_info.value.__cause__, ValidationError)


class TestOllamaLLMProviderUsageValidation:
    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ("prompt_eval_count", "eval_count"),
        [
            (None, 4),
            ("not int", 4),
            (12.5, 4),
            (True, 4),
            (-1, 4),
            (12, None),
            (12, "not int"),
            (12, 4.5),
            (12, True),
            (12, -1),
        ],
    )
    async def test_invalid_usage_raises_response_validation_error(
        self,
        prompt_eval_count: object,
        eval_count: object,
    ) -> None:
        provider, _ = make_provider(
            chat_result=SimpleNamespace(
                message=SimpleNamespace(content=ExampleOutput(value="done").model_dump_json()),
                model="llama3.1:8b",
                prompt_eval_count=prompt_eval_count,
                eval_count=eval_count,
            )
        )

        with pytest.raises(LLMResponseValidationError) as exc_info:
            await provider.generate_structured(
                request=make_request(),
                output_model=ExampleOutput,
                context=make_context(),
            )

        assert exc_info.value.code == "LLM_RESPONSE_VALIDATION_ERROR"
        assert str(exc_info.value) == "Ollama did not return usage information."

    @pytest.mark.asyncio
    async def test_zero_usage_is_accepted(self) -> None:
        provider, _ = make_provider(
            chat_result=make_ollama_response(
                content=ExampleOutput(value="done").model_dump_json(),
                prompt_eval_count=0,
                eval_count=0,
            )
        )

        response = await provider.generate_structured(
            request=make_request(),
            output_model=ExampleOutput,
            context=make_context(),
        )

        assert response.meta.usage.input_tokens == 0
        assert response.meta.usage.output_tokens == 0
        assert response.meta.usage.total_tokens == 0


class TestOllamaLLMProviderSDKExceptionMapping:
    @pytest.mark.asyncio
    @pytest.mark.parametrize("status_code", [401, 403])
    async def test_authentication_error_maps_to_llm_authentication_error(
        self, status_code: int
    ) -> None:
        sdk_error = make_ollama_response_error(status_code)
        provider, _ = make_provider(chat_side_effect=sdk_error)

        with pytest.raises(LLMAuthenticationError) as exc_info:
            await provider.generate_structured(
                request=make_request(),
                output_model=ExampleOutput,
                context=make_context(),
            )

        assert exc_info.value.code == "LLM_AUTHENTICATION_ERROR"
        assert exc_info.value.retryable is False
        assert str(exc_info.value) == "Ollama authentication failed."
        assert exc_info.value.__cause__ is sdk_error
        assert "sdk-error-secret-marker" not in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_timeout_error_maps_to_llm_timeout_error(self) -> None:
        sdk_error = make_ollama_response_error(408)
        provider, _ = make_provider(chat_side_effect=sdk_error)

        with pytest.raises(LLMTimeoutError) as exc_info:
            await provider.generate_structured(
                request=make_request(),
                output_model=ExampleOutput,
                context=make_context(),
            )

        assert exc_info.value.code == "LLM_TIMEOUT_ERROR"
        assert exc_info.value.retryable is True
        assert str(exc_info.value) == "Ollama request timed out."
        assert exc_info.value.__cause__ is sdk_error

    @pytest.mark.asyncio
    async def test_rate_limit_error_maps_to_llm_rate_limit_error(self) -> None:
        sdk_error = make_ollama_response_error(429)
        provider, _ = make_provider(chat_side_effect=sdk_error)

        with pytest.raises(LLMRateLimitError) as exc_info:
            await provider.generate_structured(
                request=make_request(),
                output_model=ExampleOutput,
                context=make_context(),
            )

        assert exc_info.value.code == "LLM_RATE_LIMIT_ERROR"
        assert exc_info.value.retryable is True
        assert str(exc_info.value) == "Ollama rate limit exceeded."
        assert exc_info.value.__cause__ is sdk_error

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ("status_code", "retryable"),
        [
            (409, True),
            (500, True),
            (503, True),
            (400, False),
            (404, False),
            (-1, False),
            (True, False),
            (False, False),
        ],
    )
    async def test_response_error_maps_to_provider_error_by_status_code(
        self,
        status_code: int,
        retryable: bool,
    ) -> None:
        sdk_error = make_ollama_response_error(status_code)
        provider, _ = make_provider(chat_side_effect=sdk_error)

        with pytest.raises(LLMProviderError) as exc_info:
            await provider.generate_structured(
                request=make_request(),
                output_model=ExampleOutput,
                context=make_context(),
            )

        assert exc_info.value.code == "LLM_PROVIDER_ERROR"
        assert exc_info.value.retryable is retryable
        assert str(exc_info.value) == "Ollama provider request failed."
        assert exc_info.value.__cause__ is sdk_error

    @pytest.mark.asyncio
    async def test_connection_error_maps_to_retryable_provider_error(self) -> None:
        sdk_error = ConnectionError("local-secret-marker")
        provider, _ = make_provider(chat_side_effect=sdk_error)

        with pytest.raises(LLMProviderError) as exc_info:
            await provider.generate_structured(
                request=make_request(),
                output_model=ExampleOutput,
                context=make_context(),
            )

        assert exc_info.value.code == "LLM_PROVIDER_ERROR"
        assert exc_info.value.retryable is True
        assert str(exc_info.value) == "Ollama connection failed."
        assert exc_info.value.__cause__ is sdk_error
        assert "local-secret-marker" not in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_httpx_timeout_maps_to_llm_timeout_error(self) -> None:
        sdk_error = httpx.ReadTimeout("timeout-secret-marker", request=make_httpx_request())
        provider, _ = make_provider(chat_side_effect=sdk_error)

        with pytest.raises(LLMTimeoutError) as exc_info:
            await provider.generate_structured(
                request=make_request(),
                output_model=ExampleOutput,
                context=make_context(),
            )

        assert exc_info.value.code == "LLM_TIMEOUT_ERROR"
        assert exc_info.value.retryable is True
        assert str(exc_info.value) == "Ollama request timed out."
        assert exc_info.value.__cause__ is sdk_error
        assert "timeout-secret-marker" not in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_request_error_maps_to_non_retryable_provider_error(self) -> None:
        sdk_error = make_ollama_request_error()
        provider, _ = make_provider(chat_side_effect=sdk_error)

        with pytest.raises(LLMProviderError) as exc_info:
            await provider.generate_structured(
                request=make_request(),
                output_model=ExampleOutput,
                context=make_context(),
            )

        assert exc_info.value.code == "LLM_PROVIDER_ERROR"
        assert exc_info.value.retryable is False
        assert str(exc_info.value) == "Ollama provider request failed."
        assert exc_info.value.__cause__ is sdk_error
        assert "sdk-request-secret-marker" not in str(exc_info.value)


class TestOllamaLLMProviderExceptionPropagation:
    @pytest.mark.asyncio
    async def test_existing_llm_error_propagates_unchanged(self) -> None:
        llm_error = LLMRateLimitError("existing error")
        provider, _ = make_provider(chat_side_effect=llm_error)

        with pytest.raises(LLMError) as exc_info:
            await provider.generate_structured(
                request=make_request(),
                output_model=ExampleOutput,
                context=make_context(),
            )

        assert exc_info.value is llm_error

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "unexpected_error",
        [
            RuntimeError("unexpected-secret-marker"),
            TypeError("type-error-secret-marker"),
            KeyError("key-error-secret-marker"),
        ],
    )
    async def test_unexpected_exception_propagates_unchanged(
        self,
        unexpected_error: BaseException,
    ) -> None:
        provider, _ = make_provider(chat_side_effect=unexpected_error)

        with pytest.raises(BaseException) as exc_info:
            await provider.generate_structured(
                request=make_request(),
                output_model=ExampleOutput,
                context=make_context(),
            )

        assert exc_info.value is unexpected_error


class TestOllamaLLMProviderClientLifecycle:
    @pytest.mark.asyncio
    async def test_client_close_not_called_on_success(self) -> None:
        provider, _ = make_provider(
            chat_result=make_ollama_response(content=ExampleOutput(value="ok").model_dump_json())
        )

        await provider.generate_structured(
            request=make_request(),
            output_model=ExampleOutput,
            context=make_context(),
        )

        provider._client.close.assert_not_awaited()  # type: ignore

    @pytest.mark.asyncio
    async def test_client_close_not_called_on_failure(self) -> None:
        provider, _ = make_provider(chat_side_effect=RuntimeError("fail"))

        with pytest.raises(RuntimeError):
            await provider.generate_structured(
                request=make_request(),
                output_model=ExampleOutput,
                context=make_context(),
            )

        provider._client.close.assert_not_awaited()  # type: ignore


class TestOllamaLLMProviderPublicExport:
    def test_ollama_provider_exported(self) -> None:
        from app.llm.providers import OllamaLLMProvider

        assert OllamaLLMProvider is not None

    def test_openai_provider_export_unchanged(self) -> None:

        assert OpenAILLMProvider is not None
