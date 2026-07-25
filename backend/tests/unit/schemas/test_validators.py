import pytest
from app.schemas.validators import (
    normalize_lowercase,
    normalize_uppercase,
    strip_optional_text,
)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, None),
        ("  ", None),
        ("", None),
        ("  text  ", "text"),
    ],
)
def test_strip_optional_text(value: str | None, expected: str | None) -> None:
    assert strip_optional_text(value) == expected


def test_normalize_lowercase() -> None:
    assert normalize_lowercase("  Some-Slug ") == "some-slug"


def test_normalize_uppercase() -> None:
    assert normalize_uppercase("  sku-1 ") == "SKU-1"
