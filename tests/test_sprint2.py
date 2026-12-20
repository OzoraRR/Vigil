import joblib
import numpy as np
import polars as pl
import pytest

from vigil.experiment import (
    FIELDS,
    SETS,
    VERSION,
    features,
    fit_preprocess,
    flags,
    load_bundle,
    metrics,
    ranking,
    sklearn,
    transform,
)
from vigil.splits import assign, check_split, session_ids, timestamp


def test_session_order_overlap_and_boundary():
    # First interval ends at 100. Nested interval ends earlier.
    key = np.array([7, 7, 7, 7, 8])
    start = np.array([220, 20, 0, 341, 0]) * 10**6
    durations = np.array([0, 1, 100, 0, 0]) * 10**6
    np.testing.assert_array_equal(session_ids(key, start, durations), [0, 0, 0, 1, 2])


def test_time_precision():
    assert timestamp("4/7/2017 1:00") - timestamp("04/07/2017 12:59:59") == 1


def test_mixed_groups_and_holdouts():
    df = pl.DataFrame(
        {
            "day": [3, 4, 4, 4, 5, 5, 6, 7],
            "group": [0, 1, 2, 2, 3, 3, 4, 5],
            "fingerprint": list(range(8)),
            "label": ["BENIGN"] * 3
            + ["attack", "attack", "BENIGN", "attack", "BENIGN"],
        }
    )
    result = assign(df)
    assert result["temporal"].to_list() == [0, 1, 4, 4, 2, 2, 2, 3]
    assert result["grouped"].to_list()[:4] == [0, 1, 5, 5]
    assert result["grouped"][4] == result["grouped"][5] >= 2
    assert result["grouped"][-1] == 5


@pytest.mark.parametrize("column", [0, 1])
def test_overlap_detected(column):
    keys = [np.array([0, 1]), np.array([0, 1])]
    keys[column][1] = 0
    with pytest.raises(AssertionError):
        check_split(*keys, np.array([0, 3]), np.array([False, False]), np.array([3, 7]))


def test_train_median_and_missing_indicator():
    x = np.array([[0.0, 1], [4.0, 0], [np.nan, 1]])
    prep = fit_preprocess(x, ["duration_s", "syn"], True)
    out = transform(np.array([[np.nan, 1], [10000.0, 0]]), prep)
    np.testing.assert_allclose(out[0], [np.log1p(2), 1, 1])
    assert out[1, 2] == 0 and prep["median"][0] == 2
    with pytest.raises(ValueError):
        fit_preprocess(np.array([[np.nan]]), ["pps"], False)


def test_zero_denominators_and_metadata_exclusion():
    df = pl.DataFrame({k: [0.0] for k in SETS["D"]}).with_columns(
        pl.lit(1.0).alias("fwd_packets")
    )
    x = features(df)
    assert x["pps"][0] is None and x["byte_ratio"][0] is None
    assert x["packet_ratio"][0] == 1 and x["avg_bytes"][0] == 0
    assert set(SETS["C"]) == set(FIELDS)
    assert all(set(k) <= set(x.columns) for k in SETS.values())


def test_threshold_equality_and_manual_rates():
    pred = flags(np.array([0.6, 0.59, 0.61, 0.91]), 0.6)
    assert pred.tolist() == [False, False, True, True]
    y = np.array([False, True, True, False])
    report = metrics(y, pred)
    assert report["recall"] == report["fpr"] == 0.5
    assert metrics(~np.ones(4, dtype=bool), pred)["recall"] is None


def test_validation_policy():
    a = {"id": "A", "recall": 0.8, "fpr": 0.009, "width": 13}
    b = {"id": "B", "recall": 0.99, "fpr": 0.02, "width": 15}
    assert min([a, b], key=ranking) == a


def test_incompatible_bundle(tmp_path):
    path = tmp_path / "fixture.joblib"
    joblib.dump(
        {
            "version": VERSION,
            "prep": {"names": ["duration_s"]},
            "sklearn": sklearn.__version__,
        },
        path,
    )
    with pytest.raises(ValueError, match="Incompatible"):
        load_bundle(path, ["syn"])
