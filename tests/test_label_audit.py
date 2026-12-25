import polars as pl
import pytest

from vigil.label_audit import FAMILIES, targets


def test_all_targets_and_mixed_session():
    labels = ["BENIGN", *(label for group in FAMILIES.values() for label in group)]
    frame = pl.DataFrame({"label": labels, "group": [1] * len(labels)})
    out = targets(frame)
    assert out.select(frame.columns).equals(frame)
    assert out["binary"].to_list() == ["BENIGN"] + ["ATTACK"] * 12
    assert out["family"].null_count() == 1
    assert out["family"][0] is None
    assert out["family"].drop_nulls().n_unique() == 6
    assert out["family"][labels.index("Web Attack – Brute Force")] == "Web Attack"
    assert out["family"][labels.index("SSH-Patator")] == "Brute Force"


@pytest.mark.parametrize("bad", [None, "", "UNKNOWN"])
def test_unknown_label_never_becomes_attack(bad):
    with pytest.raises(ValueError):
        targets(pl.DataFrame({"label": ["BENIGN", bad]}))


def test_exclusion_keeps_other_rows_in_mixed_sessions():
    from vigil.scope import require_scoped

    frame = pl.DataFrame(
        {
            "label": ["BENIGN", "Infiltration", "Heartbleed", "Bot"],
            "group": [1, 1, 2, 3],
        }
    )
    with pytest.raises(ValueError, match="Excluded"):
        require_scoped(frame)
    out = targets(frame)
    require_scoped(out)
    assert out["label"].to_list() == ["BENIGN", "Bot"]
    assert out["binary"].to_list() == ["BENIGN", "ATTACK"]
    assert out["group"].to_list() == [1, 3]
