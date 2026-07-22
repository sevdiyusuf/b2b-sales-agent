from pydantic import BaseModel, ConfigDict, field_validator


class TechnicalSpecification(BaseModel):
    model_config = ConfigDict(frozen=True)

    name: str
    value: str
    unit: str | None

    @field_validator("name", "value")
    @classmethod
    def validate_non_empty_string(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Field cannot be empty or whitespace-only")
        return stripped

    @field_validator("unit")
    @classmethod
    def validate_unit(cls, v: str | None) -> str | None:
        if v is None:
            return None
        stripped = v.strip()
        return stripped if stripped else None


class TechnicalRequirement(BaseModel):
    model_config = ConfigDict(frozen=True)

    product_type: str
    quantity: float | None
    unit: str | None
    preferred_manufacturer: str | None
    model_number: str | None
    specifications: tuple[TechnicalSpecification, ...]
    notes: tuple[str, ...]
    confidence: float

    @field_validator("product_type")
    @classmethod
    def validate_product_type(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Product type cannot be empty or whitespace-only")
        return stripped

    @field_validator("quantity")
    @classmethod
    def validate_quantity(cls, v: float | None) -> float | None:
        if v is not None and v <= 0.0:
            raise ValueError("Quantity must be greater than zero if provided")
        return v

    @field_validator("unit", "preferred_manufacturer", "model_number")
    @classmethod
    def validate_optional_string(cls, v: str | None) -> str | None:
        if v is None:
            return None
        stripped = v.strip()
        return stripped if stripped else None

    @field_validator("notes")
    @classmethod
    def validate_notes(cls, v: tuple[str, ...]) -> tuple[str, ...]:
        stripped_notes = [note.strip() for note in v]
        for note in stripped_notes:
            if not note:
                raise ValueError("Note cannot be empty or whitespace-only")
        return tuple(stripped_notes)

    @field_validator("confidence")
    @classmethod
    def validate_confidence(cls, v: float) -> float:
        if not (0.0 <= v <= 1.0):
            raise ValueError("Confidence must be between 0.0 and 1.0")
        return v


class TechnicalRequestAnalysis(BaseModel):
    model_config = ConfigDict(frozen=True)

    summary: str
    requirements: tuple[TechnicalRequirement, ...]
    general_constraints: tuple[str, ...]
    clarifying_questions: tuple[str, ...]

    @field_validator("summary")
    @classmethod
    def validate_summary(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Summary cannot be empty or whitespace-only")
        return stripped

    @field_validator("general_constraints", "clarifying_questions")
    @classmethod
    def validate_string_tuples(cls, v: tuple[str, ...]) -> tuple[str, ...]:
        stripped_items = [item.strip() for item in v]
        for item in stripped_items:
            if not item:
                raise ValueError("Item cannot be empty or whitespace-only")
        return tuple(stripped_items)
