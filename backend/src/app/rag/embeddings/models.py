from enum import StrEnum
from math import isfinite
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class EmbeddingPurpose(StrEnum):
    query = "query"
    document = "document"


class EmbeddingRequest(BaseModel):
    model_config = ConfigDict(frozen=True)

    purpose: EmbeddingPurpose
    texts: tuple[str, ...]

    @field_validator("texts", mode="before")
    @classmethod
    def normalize_texts(cls, v: Any) -> Any:
        if isinstance(v, list):
            return tuple(v)
        return v

    @field_validator("texts")
    @classmethod
    def validate_texts(cls, v: tuple[str, ...]) -> tuple[str, ...]:
        if len(v) == 0:
            raise ValueError("At least one text is required")
        cleaned = []
        for text in v:
            if not isinstance(text, str):
                raise ValueError("All items in texts must be strings")
            stripped = text.strip()
            if not stripped:
                raise ValueError("Text cannot be empty or whitespace-only")
            cleaned.append(stripped)
        return tuple(cleaned)


class EmbeddingVector(BaseModel):
    model_config = ConfigDict(frozen=True)

    values: tuple[float, ...]

    @field_validator("values", mode="before")
    @classmethod
    def normalize_values(cls, v: Any) -> Any:
        if isinstance(v, list):
            return tuple(v)
        return v

    @field_validator("values")
    @classmethod
    def validate_values(cls, v: tuple[float, ...]) -> tuple[float, ...]:
        if len(v) == 0:
            raise ValueError("At least one value is required")
        for val in v:
            if isinstance(val, bool):
                raise ValueError("Boolean values are not allowed")
            if not isinstance(val, (int, float)):
                raise ValueError("All values must be numbers")
            if not isfinite(val):
                raise ValueError("All values must be finite numbers")
        return tuple(float(val) for val in v)


class EmbeddingUsage(BaseModel):
    model_config = ConfigDict(frozen=True)

    input_tokens: int

    @field_validator("input_tokens")
    @classmethod
    def validate_input_tokens(cls, v: int) -> int:
        if isinstance(v, bool):
            raise ValueError("Boolean value is not allowed")
        if v < 0:
            raise ValueError("Input tokens cannot be negative")
        return v


class EmbeddingResponseMeta(BaseModel):
    model_config = ConfigDict(frozen=True)

    request_id: str
    provider: str
    model: str
    duration_ms: float
    dimensions: int
    input_count: int
    usage: EmbeddingUsage

    @field_validator("provider", "model")
    @classmethod
    def validate_provider_model(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Cannot be empty or whitespace-only")
        return stripped

    @field_validator("duration_ms")
    @classmethod
    def validate_duration_ms(cls, v: float) -> float:
        if v < 0:
            raise ValueError("Duration cannot be negative")
        return v

    @field_validator("dimensions")
    @classmethod
    def validate_dimensions(cls, v: int) -> int:
        if isinstance(v, bool):
            raise ValueError("Boolean value is not allowed")
        if v <= 0:
            raise ValueError("Dimensions must be a positive integer")
        return v

    @field_validator("input_count")
    @classmethod
    def validate_input_count(cls, v: int) -> int:
        if isinstance(v, bool):
            raise ValueError("Boolean value is not allowed")
        if v <= 0:
            raise ValueError("Input count must be a positive integer")
        return v


class EmbeddingResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    vectors: tuple[EmbeddingVector, ...]
    meta: EmbeddingResponseMeta

    @field_validator("vectors", mode="before")
    @classmethod
    def normalize_vectors(cls, v: Any) -> Any:
        if isinstance(v, list):
            return tuple(v)
        return v

    @model_validator(mode="after")
    def validate_response_invariants(self) -> "EmbeddingResponse":
        if len(self.vectors) != self.meta.input_count:
            raise ValueError("Number of vectors must match input count")

        if len(self.vectors) == 0:
            raise ValueError("At least one vector is required")

        expected_dim = self.meta.dimensions
        for vector in self.vectors:
            if len(vector.values) != expected_dim:
                raise ValueError(f"All vectors must have dimension {expected_dim}")

        return self
