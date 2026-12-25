import numpy as np

from vigil.fusion import apply_rule, decide, tune


def test_preserve_conflict_and_threshold_equality():
    p = np.array([0.2, 0.1, 0.1, 0.1, 0.01])
    g = np.array([1, 1, 1, 1, 0], dtype=bool)
    labels = np.array(["Botnet"] * 4 + [""])
    c = np.array([0.999, 0.999, 0.999, 0.6, 0])
    s = np.array([0.01, 0.02, 0.019, 0.1, 0.1])
    attack, review = decide(
        p, g, labels, c, s, s > 0.07, {"Botnet": [0, 0.999, 0.02, 0.2]}
    )
    assert attack.tolist() == [True, True, False, True, False]
    assert review.tolist() == [False] * 4 + [True]


def test_tuning_keeps_weak_attacks():
    p = np.array([0.018, 0.018, 0.3, 0.5])
    c = np.ones(4)
    s = np.array([0.024, 0.01, 0.01, 0.01])
    y = np.array([True, False, True, True])
    h = np.zeros_like(y)
    rule = tune(p, c, s, h, y, "combined")
    np.testing.assert_array_equal(apply_rule(p, c, s, h, rule), y)
