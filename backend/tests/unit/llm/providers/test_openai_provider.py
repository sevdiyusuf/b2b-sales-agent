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
from app.llm.providers import OpenAILLMProvider
from openai import (
    APIConnectionError,
    APIError,
    APIStatusError,
    APITimeoutError,
    AsyncOpenAI,
    AuthenticationError,
    RateLimitError,
)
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


def make_response(
    *,
    output_parsed: BaseModel | None = None,
    model: str | None = "gpt-4o-response",
    usage: object = SimpleNamespace(input_tokens=11, output_tokens=7, total_tokens=18),
) -> SimpleNamespace:
    response = SimpleNamespace(
        output_parsed=output_parsed,
        model=model,
    )
    if usage is not ...:
        response.usage = usage
    return response


def make_provider(
    *,
    parse_result: object | None = None,
    parse_side_effect: BaseException | None = None,
    model: str = "  gpt-4o-mini  ",
) -> tuple[OpenAILLMProvider, AsyncMock]:
    parse_mock = AsyncMock()
    if parse_side_effect is not None:
        parse_mock.side_effect = parse_side_effect
    else:
        parse_mock.return_value = parse_result

    fake_client = SimpleNamespace(
        responses=SimpleNamespace(parse=parse_mock),
    )
    provider = OpenAILLMProvider(
        client=cast(AsyncOpenAI, fake_client),
        model=model,
    )
    return provider, parse_mock


def make_httpx_request() -> httpx.Request:
    return httpx.Request("POST", "https://api.openai.test/v1/responses")


def make_httpx_response(status_code: int) -> httpx.Response:
    return httpx.Response(
        status_code,
        request=make_httpx_request(),
        headers={"x-request-id": "provider-secret-marker"},
    )


def make_authentication_error() -> AuthenticationError:
    return AuthenticationError(
        "sdk-auth-secret-marker",
        response=make_httpx_response(401),
        body={"error": "sdk-auth-secret-marker"},
    )


def make_rate_limit_error() -> RateLimitError:
    return RateLimitError(
        "sdk-rate-secret-marker",
        response=make_httpx_response(429),
        body={"error": "sdk-rate-secret-marker"},
    )


def make_api_timeout_error() -> APITimeoutError:
    return APITimeoutError(request=make_httpx_request())


def make_api_connection_error() -> APIConnectionError:
    return APIConnectionError(
        message="sdk-connection-secret-marker",
        request=make_httpx_request(),
    )


def make_api_status_error(status_code: int) -> APIStatusError:
    return APIStatusError(
        f"sdk-status-secret-marker-{status_code}",
        response=make_httpx_response(status_code),
        body={"error": f"sdk-status-secret-marker-{status_code}"},
    )


def make_api_error() -> APIError:
    return APIError(
        "sdk-api-secret-marker",
        request=make_httpx_request(),
        body={"error": "sdk-api-secret-marker"},
    )


def make_pydantic_validation_error() -> ValidationError:
    try:
        ExampleOutput.model_validate({})
    except ValidationError as exc:
        return exc
    raise AssertionError("Expected a ValidationError instance.")


class TestOpenAILLMProviderConstructor:
    def test_provider_name_is_openai(self) -> None:
        provider, _ = make_provider(
            parse_result=make_response(output_parsed=ExampleOutput(value="ok"))
        )

        assert provider.provider_name == "openai"

    def test_empty_model_raises_configuration_error(self) -> None:
        fake_client = cast(
            AsyncOpenAI, SimpleNamespace(responses=SimpleNamespace(parse=AsyncMock()))
        )

        with pytest.raises(LLMConfigurationError) as exc_info:
            OpenAILLMProvider(client=fake_client, model="")

        assert exc_info.value.code == "LLM_CONFIGURATION_ERROR"

    def test_whitespace_model_raises_configuration_error(self) -> None:
        fake_client = cast(
            AsyncOpenAI, SimpleNamespace(responses=SimpleNamespace(parse=AsyncMock()))
        )

        with pytest.raises(LLMConfigurationError) as exc_info:
            OpenAILLMProvider(client=fake_client, model="   ")

        assert exc_info.value.code == "LLM_CONFIGURATION_ERROR"


class TestOpenAILLMProviderSuccess:
    @pytest.mark.asyncio
    async def test_successful_structured_output_mapping(self) -> None:
        output = ExampleOutput(value="done")
        provider, parse_mock = make_provider(
            parse_result=make_response(
                output_parsed=output,
                model="  gpt-4o-response  ",
                usage=SimpleNamespace(input_tokens=11, output_tokens=7, total_tokens=18),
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

        parse_mock.assert_awaited_once_with(
            model="gpt-4o-mini",
            input=[
                {"role": "system", "content": "System instructions"},
                {"role": "user", "content": "User secret marker"},
            ],
            text_format=ExampleOutput,
        )
        assert response.output is output
        assert response.meta.request_id == "req-123"
        assert response.meta.provider == "openai"
        assert response.meta.model == "gpt-4o-response"
        assert response.meta.usage.input_tokens == 11
        assert response.meta.usage.output_tokens == 7
        assert response.meta.usage.total_tokens == 18
        assert response.meta.duration_ms >= 0
        assert request.model_dump(mode="python") == request_snapshot

    @pytest.mark.asyncio
    @pytest.mark.parametrize("response_model", [None, "", "   "])
    async def test_response_model_falls_back_to_constructor_model(
        self,
        response_model: str | None,
    ) -> None:
        provider, _ = make_provider(
            parse_result=make_response(
                output_parsed=ExampleOutput(value="done"),
                model=response_model,
            )
        )

        response = await provider.generate_structured(
            request=make_request(),
            output_model=ExampleOutput,
            context=make_context(),
        )

        assert response.meta.model == "gpt-4o-mini"


class TestOpenAILLMProviderOutputValidation:
    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ("parse_result", "parse_side_effect"),
        [
            (make_response(output_parsed=None), None),
            (make_response(output_parsed=DifferentOutput(other=3)), None),
            (None, make_pydantic_validation_error()),
        ],
    )
    async def test_invalid_output_raises_response_validation_error(
        self,
        parse_result: SimpleNamespace | None,
        parse_side_effect: ValidationError | None,
    ) -> None:
        provider, _ = make_provider(
            parse_result=parse_result,
            parse_side_effect=parse_side_effect,
        )
        request = make_request(user_content="user-secret-marker")

        with pytest.raises(LLMResponseValidationError) as exc_info:
            await provider.generate_structured(
                request=request,
                output_model=ExampleOutput,
                context=make_context(),
            )

        assert exc_info.value.code == "LLM_RESPONSE_VALIDATION_ERROR"
        assert exc_info.value.retryable is False
        assert "user-secret-marker" not in str(exc_info.value)


class TestOpenAILLMProviderUsageValidation:
    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "usage",
        [
            ...,
            None,
            SimpleNamespace(output_tokens=7, total_tokens=18),
            SimpleNamespace(input_tokens=None, output_tokens=7, total_tokens=18),
            SimpleNamespace(input_tokens=11, total_tokens=18),
            SimpleNamespace(input_tokens=11, output_tokens=None, total_tokens=18),
            SimpleNamespace(input_tokens=11, output_tokens=7),
            SimpleNamespace(input_tokens=11, output_tokens=7, total_tokens=None),
            SimpleNamespace(input_tokens=-1, output_tokens=7, total_tokens=6),
            SimpleNamespace(input_tokens=11, output_tokens=7, total_tokens=999),
        ],
    )
    async def test_invalid_usage_raises_response_validation_error(self, usage: object) -> None:
        provider, _ = make_provider(
            parse_result=make_response(
                output_parsed=ExampleOutput(value="done"),
                usage=usage,
            )
        )

        with pytest.raises(LLMResponseValidationError) as exc_info:
            await provider.generate_structured(
                request=make_request(),
                output_model=ExampleOutput,
                context=make_context(),
            )

        assert exc_info.value.code == "LLM_RESPONSE_VALIDATION_ERROR"
        assert exc_info.value.retryable is False


class TestOpenAILLMProviderSDKExceptionMapping:
    @pytest.mark.asyncio
    async def test_authentication_error_maps_to_llm_authentication_error(self) -> None:
        sdk_error = make_authentication_error()
        provider, _ = make_provider(parse_side_effect=sdk_error)

        with pytest.raises(LLMAuthenticationError) as exc_info:
            await provider.generate_structured(
                request=make_request(),
                output_model=ExampleOutput,
                context=make_context(),
            )

        assert exc_info.value.code == "LLM_AUTHENTICATION_ERROR"
        assert exc_info.value.retryable is False
        assert str(exc_info.value) == "OpenAI authentication failed."
        assert exc_info.value.__cause__ is sdk_error
        assert "sdk-auth-secret-marker" not in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_rate_limit_error_maps_to_llm_rate_limit_error(self) -> None:
        sdk_error = make_rate_limit_error()
        provider, _ = make_provider(parse_side_effect=sdk_error)

        with pytest.raises(LLMRateLimitError) as exc_info:
            await provider.generate_structured(
                request=make_request(),
                output_model=ExampleOutput,
                context=make_context(),
            )

        assert exc_info.value.code == "LLM_RATE_LIMIT_ERROR"
        assert exc_info.value.retryable is True
        assert str(exc_info.value) == "OpenAI rate limit exceeded."
        assert exc_info.value.__cause__ is sdk_error

    @pytest.mark.asyncio
    async def test_timeout_error_maps_to_llm_timeout_error(self) -> None:
        sdk_error = make_api_timeout_error()
        provider, _ = make_provider(parse_side_effect=sdk_error)

        with pytest.raises(LLMTimeoutError) as exc_info:
            await provider.generate_structured(
                request=make_request(),
                output_model=ExampleOutput,
                context=make_context(),
            )

        assert exc_info.value.code == "LLM_TIMEOUT_ERROR"
        assert exc_info.value.retryable is True
        assert str(exc_info.value) == "OpenAI request timed out."
        assert exc_info.value.__cause__ is sdk_error

    @pytest.mark.asyncio
    async def test_connection_error_maps_to_retryable_provider_error(self) -> None:
        sdk_error = make_api_connection_error()
        provider, _ = make_provider(parse_side_effect=sdk_error)

        with pytest.raises(LLMProviderError) as exc_info:
            await provider.generate_structured(
                request=make_request(),
                output_model=ExampleOutput,
                context=make_context(),
            )

        assert exc_info.value.code == "LLM_PROVIDER_ERROR"
        assert exc_info.value.retryable is True
        assert str(exc_info.value) == "OpenAI connection failed."
        assert exc_info.value.__cause__ is sdk_error

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ("status_code", "retryable"),
        [
            (408, True),
            (409, True),
            (429, True),
            (500, True),
            (503, True),
            (400, False),
            (403, False),
            (404, False),
        ],
    )
    async def test_api_status_error_maps_to_provider_error_by_status_code(
        self,
        status_code: int,
        retryable: bool,
    ) -> None:
        sdk_error = make_api_status_error(status_code)
        provider, _ = make_provider(parse_side_effect=sdk_error)

        with pytest.raises(LLMProviderError) as exc_info:
            await provider.generate_structured(
                request=make_request(),
                output_model=ExampleOutput,
                context=make_context(),
            )

        assert exc_info.value.code == "LLM_PROVIDER_ERROR"
        assert exc_info.value.retryable is retryable
        assert str(exc_info.value) == "OpenAI provider request failed."
        assert exc_info.value.__cause__ is sdk_error

    @pytest.mark.asyncio
    async def test_generic_api_error_maps_to_non_retryable_provider_error(self) -> None:
        sdk_error = make_api_error()
        provider, _ = make_provider(parse_side_effect=sdk_error)

        with pytest.raises(LLMProviderError) as exc_info:
            await provider.generate_structured(
                request=make_request(),
                output_model=ExampleOutput,
                context=make_context(),
            )

        assert exc_info.value.code == "LLM_PROVIDER_ERROR"
        assert exc_info.value.retryable is False
        assert str(exc_info.value) == "OpenAI provider request failed."
        assert exc_info.value.__cause__ is sdk_error


class TestOpenAILLMProviderExceptionPropagation:
    @pytest.mark.asyncio
    async def test_unexpected_runtime_error_propagates_unchanged(self) -> None:
        runtime_error = RuntimeError("unexpected-secret-marker")
        provider, _ = make_provider(parse_side_effect=runtime_error)

        with pytest.raises(RuntimeError) as exc_info:
            await provider.generate_structured(
                request=make_request(),
                output_model=ExampleOutput,
                context=make_context(),
            )

        assert exc_info.value is runtime_error

    @pytest.mark.asyncio
    async def test_existing_llm_error_propagates_unchanged(self) -> None:
        llm_error = LLMRateLimitError("existing-llm-error")
        provider, _ = make_provider(parse_side_effect=llm_error)

        with pytest.raises(LLMError) as exc_info:
            await provider.generate_structured(
                request=make_request(),
                output_model=ExampleOutput,
                context=make_context(),
            )

        assert exc_info.value is llm_error
