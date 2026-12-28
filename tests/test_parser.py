import csv
from pathlib import Path

import pytest

from vigil.mapping import CIC, Mapping
from vigil.parser import parse_flow

POSITIONS = CIC.preview(
    ["Flow Duration", "Total Fwd Packets", "Total Backward Packets"]
)


@pytest.mark.parametrize(
    "row, expected",
    [
        (["1500000", "2", "1"], (1.5, 2, 1)),
        (["0", "1", "0"], (0.0, 1, 0)),
    ],
)
def test_parse_valid_flow(row, expected):
    seconds, forward, backward = expected
    assert parse_flow(row, POSITIONS, CIC.unit) == {
        "duration_s": seconds,
        "fwd_packets": forward,
        "bwd_packets": backward,
    }


@pytest.mark.parametrize("row", [["-500", "2", "1"], ["1500000", "", "1"]])
def test_parse_invalid_flow(row):
    with pytest.raises(ValueError):
        parse_flow(row, POSITIONS, CIC.unit)


@pytest.mark.parametrize("row", [[], ["1500000"], ["1500000", "2"]])
def test_short_row(row):
    with pytest.raises(ValueError, match="missing required columns"):
        parse_flow(row, POSITIONS, CIC.unit)


def test_trailing_column():
    row = ["1500000", "2", "1"]
    assert parse_flow(row + ["extra"], POSITIONS, CIC.unit) == parse_flow(
        row, POSITIONS, CIC.unit
    )


def test_reordered_columns_and_short_row():
    positions = CIC.preview(
        [
            "Label",
            "Total Backward Packets",
            "Flow Duration",
            "Ignored",
            "Total Fwd Packets",
        ]
    )
    row = ["ignored", "3", "1500000", "", "10"]
    assert parse_flow(row, positions, CIC.unit) == {
        "duration_s": 1.5,
        "fwd_packets": 10,
        "bwd_packets": 3,
    }
    with pytest.raises(ValueError, match="missing required columns"):
        parse_flow(row[:-1], positions, CIC.unit)


def test_equivalent_csv_units():
    seconds = Mapping("elapsed", "s", "out_packets", "in_packets")
    for filename, source in [("cic.csv", CIC), ("seconds.csv", seconds)]:
        with (Path(__file__).parent / "fixtures" / filename).open(newline="") as file:
            rows = csv.reader(file)
            positions = source.preview(next(rows))
            assert parse_flow(next(rows), positions, source.unit) == {
                "duration_s": 1.5,
                "fwd_packets": 2,
                "bwd_packets": 1,
            }
