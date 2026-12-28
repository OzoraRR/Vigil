import pytest

from vigil.mapping import CIC, Mapping


def test_mapping():
    assert CIC.preview(
        [
            " Total Fwd Packets",
            "Total Backward Packets",
            "Flow Duration",
            "Fwd Header Length",
            " Fwd Header Length",
            "Label",
        ]
    ) == {"duration_s": 2, "fwd_packets": 0, "bwd_packets": 1}


@pytest.mark.parametrize("extra", [[], ["Flow Duration"] * 2])
def test_missing_or_ambiguous(extra):
    with pytest.raises(ValueError, match="Flow Duration"):
        CIC.preview(["Total Fwd Packets", "Total Backward Packets", *extra])


def test_unknown_unit():
    with pytest.raises(ValueError, match="unit"):
        Mapping("elapsed", "?", "out_packets", "in_packets").preview(
            ["elapsed", "out_packets", "in_packets"]
        )
