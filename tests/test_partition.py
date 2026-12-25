import polars as pl
import pytest

from vigil import partition
from vigil.label_audit import targets


def sample():
    return targets(
        pl.DataFrame(
            {
                "source": ["fixture"] * 100,
                "record": range(2, 102),
                "group": range(100),
                "day": [3] * 100,
                "label": ["BENIGN"] * 100,
                "fingerprint": range(100),
            }
        )
    )


def test_locked_ratio_independent_of_input_order():
    d = sample()
    out = partition.assign(d)
    assert out.group_by("fold").len().sort("fold")["len"].to_list() == [60, 10, 15, 15]
    assert out.equals(partition.assign(d.reverse()).reverse())


@pytest.mark.parametrize("fold", [0, 1])
def test_mixed_eligibility(fold):
    d = targets(
        pl.DataFrame(
            {
                "label": [
                    "BENIGN",
                    "BENIGN",
                    "DoS Hulk",
                    "DoS Hulk",
                    "BENIGN",
                    "BENIGN",
                ],
                "group": [1] * 5 + [2],
                "fold": [fold] * 6,
            }
        )
    )
    assert partition.fit_rows(d, "binary").height == 6
    assert partition.fit_rows(d, "family").height == 2
    assert partition.fit_rows(d, "anomaly")["group"].to_list() == [2]
    for other in (2, 3):
        with pytest.raises(ValueError):
            partition.fit_rows(d.with_columns(pl.lit(other).alias("fold")), "binary")


@pytest.mark.parametrize("key", ["group", "fingerprint"])
def test_overlap_failure(key):
    d = partition.assign(sample()).with_columns(pl.lit(0).alias(key))
    with pytest.raises(ValueError, match=key):
        partition.check_overlap(d)


def test_manifest_mismatch_preserved(tmp_path, monkeypatch):
    d = sample().with_columns(pl.lit(0).alias("temporal"), pl.lit(0).alias("grouped"))
    d.write_parquet(tmp_path / "flows.parquet")
    (tmp_path / "source.sha256").write_text("fixture")
    monkeypatch.setattr(partition, "EXPECTED", [(n, n, 0, n) for n in partition.RATIOS])
    monkeypatch.setattr(partition, "COVERAGE", (1, 0))
    first = partition.freeze(tmp_path)
    assert partition.freeze(tmp_path) == first
    file = tmp_path / "split_v1" / "manifest.json"
    file.write_text("{}")
    with pytest.raises(ValueError, match="manifest"):
        partition.freeze(tmp_path)
    assert file.read_text() == "{}"
