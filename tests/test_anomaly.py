import numpy as np
import pytest

from vigil.anomaly import choose, measure, sweep


def test_incremental_counts():
    y = np.array([1, 1, 0, 0, 0], dtype=bool)
    gate = np.array([1, 0, 1, 0, 0], dtype=bool)
    flag = np.array([0, 1, 1, 1, 0], dtype=bool)
    row = measure(flag, gate, y, {"A": y})
    assert row["recovered"] == row["additional_fp"] == 1
    assert row["union_fpr"] == 2 / 3
    assert choose([row]) is None


def test_threshold_ties():
    y = np.array([True, False])
    gate = np.zeros(2, dtype=bool)
    rows = list(sweep(np.ones(100), np.array([2, 1]), gate, y, {"A": y}))
    assert all(r["cal_fpr"] == r["fpr"] == 0 and r["recall"] == 1 for r in rows)
    with pytest.raises(ValueError, match="Nonfinite"):
        list(sweep(np.array([np.nan]), np.ones(2), gate, y, {"A": y}))


def test_selection_ignores_recovery_count():
    row = {"objective": 0.4, "union_fpr": 0.02, "additional_fp": 2, "recovered": 0}
    assert choose([dict(row, objective=0.3, recovered=3), row]) == row
