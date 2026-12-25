import numpy as np
import pytest

from vigil.binary import calibrate, mappings, metrics, threshold


def test_whole_ties_and_budget():
    scores = np.array([0.9, 0.7, 0.7, 0.2])
    y = np.array([True, True, False, False])
    family = np.array(["A", "B", "", ""])
    assert threshold(scores, y, family) == 0.9
    with pytest.raises(ValueError, match="budget"):
        threshold(np.ones(4), y, family)


def test_macro_weight_and_inclusive_boundary():
    scores = np.array([0.8, 0.8, 0.8, 0.3, 0.4, 0.1, 0.1])
    y = np.array([True] * 4 + [False] * 3)
    family = np.array(["A"] * 3 + ["B", "", "", ""])
    t = threshold(scores, y, family, cap=0.4)
    assert t == 0.3
    stats = metrics(scores >= t, y, family)
    assert stats["fn"] == 0 and stats["fp"] == 1
    assert stats["score"] == pytest.approx(2 / 3)


def test_probability_maps_outside_calibration_range():
    fitted = mappings(np.array([0.1, 0.3, 0.6, 0.9]), np.array([0, 1, 0, 1]))
    for mapping in fitted.values():
        p = calibrate(mapping, np.linspace(0, 1, 101))
        assert np.all(np.diff(p) >= 0)
        assert 0 <= p.min() <= p.max() <= 1
