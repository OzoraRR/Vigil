import pytest

from vigil.units import duration_seconds


def test_equivalent_durations():
    assert duration_seconds(1_500_000, "us") == duration_seconds(1.5, "s") == 1.5


def test_unknown_unit():
    with pytest.raises(ValueError, match="unit"):
        duration_seconds(1.5, "unknown")
