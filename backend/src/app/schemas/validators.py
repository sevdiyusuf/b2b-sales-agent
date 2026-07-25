def strip_optional_text(value: str | None) -> str | None:
    if value is None:
        return None

    stripped = value.strip()
    return stripped or None


def normalize_lowercase(value: str) -> str:
    return value.strip().lower()


def normalize_uppercase(value: str) -> str:
    return value.strip().upper()
