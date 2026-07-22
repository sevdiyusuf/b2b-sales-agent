from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    app_name: str = "B2B Sales Agent API"
    app_version: str = "0.2.1"
    app_env: Literal["development", "test", "staging", "production"] = "development"
    app_host: str = "127.0.0.1"
    app_port: int = 8000
    app_debug: bool = False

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

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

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
