from functools import lru_cache
from typing import Literal, Self

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    app_name: str = "B2B Sales Agent API"
    app_version: str = "0.2.1"
    app_env: Literal["development", "test", "staging", "production"] = "development"
    app_host: str = "127.0.0.1"
    app_port: int = 8000
    app_debug: bool = False

    api_key: SecretStr | None = Field(default=None, repr=False)

    log_level: str = "INFO"
    log_json: bool = True

    llm_provider: str = "ollama"
    openai_api_key: SecretStr | None = Field(default=None, repr=False)
    openai_model: str = "gpt-5.6-terra"
    openai_timeout_seconds: float = 60.0
    ollama_host: str = "http://127.0.0.1:11434"
    ollama_model: str = "llama3.1:8b"
    ollama_timeout_seconds: float = 120.0

    cors_origins: list[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    database_url: str

    @property
    def is_production_like(self) -> bool:
        return self.app_env in {"staging", "production"}

    @property
    def docs_enabled(self) -> bool:
        return not self.is_production_like

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    @field_validator("api_key", mode="before")
    @classmethod
    def normalize_api_key(cls, value: SecretStr | str | None) -> SecretStr | None:
        if value is None:
            return None

        raw_value = value.get_secret_value() if isinstance(value, SecretStr) else value
        normalized = raw_value.strip()
        if not normalized:
            return None
        return SecretStr(normalized)

    @field_validator("cors_origins")
    @classmethod
    def validate_cors_origins(cls, value: list[str]) -> list[str]:
        normalized = [origin.strip() for origin in value if origin.strip()]
        if not normalized:
            raise ValueError("At least one CORS origin must be configured.")
        if "*" in normalized:
            raise ValueError(
                "Wildcard CORS origin is not allowed because credentialed requests are enabled."
            )
        return normalized

    @model_validator(mode="after")
    def validate_production_hardening(self) -> Self:
        if not self.is_production_like:
            return self

        if self.app_debug:
            raise ValueError("Debug mode must be disabled outside development.")

        if self.api_key is None:
            raise ValueError("API_KEY must be configured outside development.")

        return self

    @field_validator("llm_provider")
    @classmethod
    def normalize_llm_provider(cls, value: str) -> str:
        normalized = value.strip().lower()
        if not normalized:
            raise ValueError("LLM provider cannot be empty.")
        return normalized

    @field_validator("openai_api_key", mode="before")
    @classmethod
    def normalize_openai_api_key(cls, value: SecretStr | str | None) -> SecretStr | None:
        if value is None:
            return None

        raw_value = value.get_secret_value() if isinstance(value, SecretStr) else value
        normalized = raw_value.strip()
        if not normalized:
            return None
        return SecretStr(normalized)

    @field_validator("openai_model")
    @classmethod
    def normalize_openai_model(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("OpenAI model cannot be empty.")
        return normalized

    @field_validator("openai_timeout_seconds")
    @classmethod
    def validate_openai_timeout_seconds(cls, value: float) -> float:
        if value <= 0:
            raise ValueError("OpenAI timeout must be greater than zero.")
        return value

    @field_validator("ollama_host")
    @classmethod
    def normalize_ollama_host(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Ollama host cannot be empty.")
        return normalized

    @field_validator("ollama_model")
    @classmethod
    def normalize_ollama_model(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Ollama model cannot be empty.")
        return normalized

    @field_validator("ollama_timeout_seconds")
    @classmethod
    def validate_ollama_timeout_seconds(cls, value: float) -> float:
        if value <= 0:
            raise ValueError("Ollama timeout must be greater than zero.")
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
