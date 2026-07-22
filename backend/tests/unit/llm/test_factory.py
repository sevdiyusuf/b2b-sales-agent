from unittest.mock import AsyncMock, patch

import pytest
from app.core.config import Settings
from app.llm.exceptions import LLMConfigurationError
from app.llm.factory import create_llm_provider
from app.llm.providers import OllamaLLMProvider, OpenAILLMProvider


def make_test_settings(**kwargs):
    defaults = {
        "database_url": "postgresql+asyncpg://test:test@localhost/test",
        "llm_provider": "ollama",
        "ollama_host": "http://localhost:11434",
        "ollama_model": "llama3.1:8b",
        "ollama_timeout_seconds": 120.0,
        "openai_api_key": None,
        "openai_model": "gpt-5.6-terra",
        "openai_timeout_seconds": 60.0,
    }
    defaults.update(kwargs)
    return Settings(_env_file=None, **defaults)


@pytest.mark.asyncio
@patch("app.llm.factory.OllamaAsyncClient")
async def test_ollama_branch_creates_provider(mock_ollama_client):
    fake_client_instance = AsyncMock()
    fake_client_instance.close = AsyncMock()
    mock_ollama_client.return_value = fake_client_instance

    settings = make_test_settings(llm_provider="ollama")

    async with create_llm_provider(settings) as provider:
        assert isinstance(provider, OllamaLLMProvider)
        assert provider.provider_name == "ollama"

        mock_ollama_client.assert_called_once_with(
            host=settings.ollama_host, timeout=settings.ollama_timeout_seconds
        )


@pytest.mark.asyncio
@patch("app.llm.factory.AsyncOpenAI")
@patch("app.llm.factory.OllamaAsyncClient")
async def test_ollama_branch_does_not_create_openai_client(mock_ollama_client, mock_openai_client):
    fake_client_instance = AsyncMock()
    fake_client_instance.close = AsyncMock()
    mock_ollama_client.return_value = fake_client_instance

    settings = make_test_settings(llm_provider="ollama", openai_api_key="sk-test")

    async with create_llm_provider(settings):
        mock_openai_client.assert_not_called()


@pytest.mark.asyncio
@patch("app.llm.factory.OllamaAsyncClient")
async def test_ollama_branch_closes_client_on_normal_exit(mock_ollama_client):
    fake_client_instance = AsyncMock()
    fake_client_instance.close = AsyncMock()
    mock_ollama_client.return_value = fake_client_instance

    settings = make_test_settings(llm_provider="ollama")

    async with create_llm_provider(settings):
        pass

    fake_client_instance.close.assert_awaited_once()


@pytest.mark.asyncio
@patch("app.llm.factory.OllamaAsyncClient")
async def test_ollama_branch_closes_client_on_error(mock_ollama_client):
    fake_client_instance = AsyncMock()
    fake_client_instance.close = AsyncMock()
    mock_ollama_client.return_value = fake_client_instance

    settings = make_test_settings(llm_provider="ollama")
    test_error = RuntimeError("test error")

    with pytest.raises(RuntimeError) as exc_info:
        async with create_llm_provider(settings):
            raise test_error

    assert exc_info.value is test_error
    fake_client_instance.close.assert_awaited_once()


@pytest.mark.asyncio
@patch("app.llm.factory.AsyncOpenAI")
async def test_openai_branch_creates_provider(mock_openai_client):
    fake_client_instance = AsyncMock()
    fake_client_instance.close = AsyncMock()
    mock_openai_client.return_value = fake_client_instance

    settings = make_test_settings(llm_provider="openai", openai_api_key="sk-test-12345")

    async with create_llm_provider(settings) as provider:
        assert isinstance(provider, OpenAILLMProvider)
        assert provider.provider_name == "openai"

        mock_openai_client.assert_called_once_with(
            api_key="sk-test-12345", timeout=settings.openai_timeout_seconds, max_retries=0
        )


@pytest.mark.asyncio
@patch("app.llm.factory.AsyncOpenAI")
@patch("app.llm.factory.OllamaAsyncClient")
async def test_openai_branch_does_not_create_ollama_client(mock_ollama_client, mock_openai_client):
    fake_client_instance = AsyncMock()
    fake_client_instance.close = AsyncMock()
    mock_openai_client.return_value = fake_client_instance

    settings = make_test_settings(llm_provider="openai", openai_api_key="sk-test-12345")

    async with create_llm_provider(settings):
        mock_ollama_client.assert_not_called()


@pytest.mark.asyncio
@patch("app.llm.factory.AsyncOpenAI")
async def test_openai_branch_closes_client_on_normal_exit(mock_openai_client):
    fake_client_instance = AsyncMock()
    fake_client_instance.close = AsyncMock()
    mock_openai_client.return_value = fake_client_instance

    settings = make_test_settings(llm_provider="openai", openai_api_key="sk-test-12345")

    async with create_llm_provider(settings):
        pass

    fake_client_instance.close.assert_awaited_once()


@pytest.mark.asyncio
@patch("app.llm.factory.AsyncOpenAI")
async def test_openai_branch_closes_client_on_error(mock_openai_client):
    fake_client_instance = AsyncMock()
    fake_client_instance.close = AsyncMock()
    mock_openai_client.return_value = fake_client_instance

    settings = make_test_settings(llm_provider="openai", openai_api_key="sk-test-12345")
    test_error = RuntimeError("test error")

    with pytest.raises(RuntimeError) as exc_info:
        async with create_llm_provider(settings):
            raise test_error

    assert exc_info.value is test_error
    fake_client_instance.close.assert_awaited_once()


@pytest.mark.asyncio
@patch("app.llm.factory.AsyncOpenAI")
@patch("app.llm.factory.OllamaAsyncClient")
async def test_openai_branch_no_api_key_raises_config_error(mock_ollama_client, mock_openai_client):
    settings = make_test_settings(llm_provider="openai", openai_api_key=None)

    with pytest.raises(LLMConfigurationError) as exc_info:
        async with create_llm_provider(settings):
            pass

    assert exc_info.value.code == "LLM_CONFIGURATION_ERROR"
    mock_openai_client.assert_not_called()
    mock_ollama_client.assert_not_called()


@pytest.mark.asyncio
@patch("app.llm.factory.AsyncOpenAI")
@patch("app.llm.factory.OllamaAsyncClient")
async def test_unsupported_provider_raises_config_error(mock_ollama_client, mock_openai_client):
    settings = make_test_settings(llm_provider="unsupported-provider")

    with pytest.raises(LLMConfigurationError) as exc_info:
        async with create_llm_provider(settings):
            pass

    assert exc_info.value.code == "LLM_CONFIGURATION_ERROR"
    mock_openai_client.assert_not_called()
    mock_ollama_client.assert_not_called()
