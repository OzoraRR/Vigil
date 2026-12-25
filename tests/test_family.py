import numpy as np
from sklearn.isotonic import IsotonicRegression

from vigil.family import audit, normalize


def test_gate_errors_affect_family_metrics():
    y = np.array(["BENIGN", "A", "A", "B", "B"])
    gate = np.array([True, False, True, True, True])
    stats = audit(y, gate, np.array(["A", "A", "A", "B"]), ["A", "B"])
    assert stats["false_alarms"] == stats["wrong_family"] == stats["missed"] == 1
    assert stats["correct_attacks"] == 2
    assert stats["per_family"]["A"]["precision"] == 1 / 3
    assert stats["per_family"]["A"]["recall"] == 0.5
    assert stats["confusion"] == [[0, 1, 0], [1, 1, 0], [0, 1, 1]]


def test_normalization_and_zero_sum_fallback():
    raw = np.array([[0.7, 0.3], [0.4, 0.6]])
    zero = IsotonicRegression().fit([0, 1], [0, 0])
    np.testing.assert_allclose(normalize(raw, [zero, zero]), raw)
    np.testing.assert_allclose(normalize(raw, [zero, None]), [[0, 1], [0, 1]])
