from pathlib import Path

from vigil.audit import audit


def test_rate_consistency():
    with (Path(__file__).parent / "fixtures/cic.csv").open("rb") as stream:
        assert audit(stream) == {"match": 1, "zero": 1, "negative": 1, "empty": 1}
