import pytest

from vigil.validation import validate_flow


@pytest.mark.parametrize("flow", [(0.0, 1, 0), (0.0, 0, 1), (1.5, 10, 5)])
def test_valid_flow(flow):
    assert validate_flow(*flow) is None


@pytest.mark.parametrize(
    "flow",
    [
        (0.0, 0, 0),
        (1.5, 0, 0),
        (-1.0, 1, 0),
        (1.0, -1, 2),
        (1.0, 2, -1),
        (float("nan"), 1, 0),
        (float("inf"), 1, 0),
        (float("-inf"), 1, 0),
    ],
)
def test_invalid_flow(flow):
    with pytest.raises(ValueError):
        validate_flow(*flow)


@pytest.mark.parametrize("value", [2.5, "5", True, False, None])
def test_packet_counts_require_integers(value):
    with pytest.raises(ValueError, match="Forward packets must be an integer"):
        validate_flow(1.5, value, 1)
    with pytest.raises(ValueError, match="Backward packets must be an integer"):
        validate_flow(1.5, 1, value)
