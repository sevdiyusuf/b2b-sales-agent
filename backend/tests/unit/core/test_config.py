import pytest
from app.core.config import Settings
from pydantic import SecretStr, ValidationError


def test_default_settings():
    settings = Settings(
        _env_file=None, database_url="postgresql+asyncpg://test:test@localhost/test"
    )
    assert settings.llm_provider == "ollama"
    assert settings.ollama_host == "http://127.0.0.1:11434"
    assert settings.ollama_model == "llama3.1:8b"
    assert settings.ollama_timeout_seconds == 120.0
    # Verify OpenAI settings are preserved
    assert settings.openai_model == "gpt-5.6-terra"
    assert settings.openai_timeout_seconds == 60.0


def test_llm_provider_normalization():
    settings = Settings(
        _env_file=None,
        database_url="postgresql+asyncpg://test:test@localhost/test",
        llm_provider="  OPENAI  ",
    )
    assert settings.llm_provider == "openai"


def test_empty_llm_provider_rejected():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            database_url="postgresql+asyncpg://test:test@localhost/test",
            llm_provider="",
        )


def test_ollama_host_normalization():
    settings = Settings(
        _env_file=None,
        database_url="postgresql+asyncpg://test:test@localhost/test",
        ollama_host="  http://localhost:11434  ",
    )
    assert settings.ollama_host == "http://localhost:11434"


def test_empty_ollama_host_rejected():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            database_url="postgresql+asyncpg://test:test@localhost/test",
            ollama_host="",
        )


def test_whitespace_only_ollama_host_rejected():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            database_url="postgresql+asyncpg://test:test@localhost/test",
            ollama_host="   ",
        )


def test_ollama_model_normalization():
    settings = Settings(
        _env_file=None,
        database_url="postgresql+asyncpg://test:test@localhost/test",
        ollama_model="  llama3.1:70b  ",
    )
    assert settings.ollama_model == "llama3.1:70b"


def test_empty_ollama_model_rejected():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            database_url="postgresql+asyncpg://test:test@localhost/test",
            ollama_model="",
        )


def test_whitespace_only_ollama_model_rejected():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            database_url="postgresql+asyncpg://test:test@localhost/test",
            ollama_model="   ",
        )


@pytest.mark.parametrize("timeout", [0.0, -1.0, -120.0])
def test_invalid_ollama_timeout_rejected(timeout):
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            database_url="postgresql+asyncpg://test:test@localhost/test",
            ollama_timeout_seconds=timeout,
        )


def test_positive_ollama_timeout_accepted():
    settings = Settings(
        _env_file=None,
        database_url="postgresql+asyncpg://test:test@localhost/test",
        ollama_timeout_seconds=60.0,
    )
    assert settings.ollama_timeout_seconds == 60.0


def test_openai_api_key_none_when_not_provided():
    settings = Settings(
        _env_file=None,
        database_url="postgresql+asyncpg://test:test@localhost/test",
        openai_api_key=None,
    )
    assert settings.openai_api_key is None


def test_openai_api_key_not_exposed_in_repr():
    secret_key = "sk-1234567890abcdef"
    settings = Settings(
        _env_file=None,
        database_url="postgresql+asyncpg://test:test@localhost/test",
        openai_api_key=SecretStr(secret_key),
    )
    assert secret_key not in repr(settings)
    assert secret_key not in str(settings)


def test_wildcard_cors_origin_rejected():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            database_url="postgresql+asyncpg://test:test@localhost/test",
            cors_origins=["*"],
        )


def test_production_requires_api_key():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            database_url="postgresql+asyncpg://test:test@localhost/test",
            app_env="production",
        )


def test_production_rejects_debug_mode():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            database_url="postgresql+asyncpg://test:test@localhost/test",
            app_env="production",
            app_debug=True,
            api_key=SecretStr("production-key"),
        )


def test_production_settings_disable_docs():
    settings = Settings(
        _env_file=None,
        database_url="postgresql+asyncpg://test:test@localhost/test",
        app_env="production",
        api_key=SecretStr("production-key"),
    )
    assert settings.docs_enabled is False
