"""Unit conversions for the provisional CSV contract."""


def duration_seconds(value: float, unit: str) -> float:
    """Convert us or s to seconds. Raise ValueError for unsupported units."""

    if unit == "us":
        return value / 1_000_000
    elif unit == "s":
        return value
    else:
        raise ValueError(f"Unsupported unit: {unit}")
