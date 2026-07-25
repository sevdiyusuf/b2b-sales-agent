import pytest
from app.core.config import Settings
from app.core.security import AuthenticationError, require_api_key
from pydantic import SecretStr


def build_settings(**overrides) -> Settings:
    return Settings(
        _env_file=None,
        database_url="postgresql+asyncpg://test:test@localhost/test",
        **overrides,
    )


def test_request_allowed_when_api_key_not_configured():
    settings = build_settings()

    assert require_api_key(settings, None) is None


def test_request_rejected_without_key():
    settings = build_settings(api_key=SecretStr("expected-key"))

    with pytest.raises(AuthenticationError):
        require_api_key(settings, None)


def test_request_rejected_with_wrong_key():
    settings = build_settings(api_key=SecretStr("expected-key"))

    with pytest.raises(AuthenticationError):
        require_api_key(settings, "wrong-key")


def test_request_allowed_with_correct_key():
    settings = build_settings(api_key=SecretStr("expected-key"))

    assert require_api_key(settings, "expected-key") is None
