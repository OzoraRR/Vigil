import numpy as np
import polars as pl
import pytest

from vigil.context import CONTEXT, counts
from vigil.experiment import flags
from vigil.improve import (
    CONFIGS,
    SEEDS,
    TARGETS,
    cutoff,
    development,
    fit,
    policy,
    predict,
)


def test_previous_minute_no_future_or_same_bucket():
    # Unsorted. The two starts in minute 10 must never count each other.
    f = pl.DataFrame(
        {
            "seq": range(6),
            "day": [3] * 6,
            "temporal": [0] * 6,
            "minute": [11, 10, 10, 12, 14, 11],
            "src": [1, 1, 1, 1, 1, 2],
            "dst": [9, 9, 9, 9, 9, 9],
            "port": [80, 80, 81, 80, 80, 80],
        }
    )
    got = counts(f, 1)
    assert got["pair_starts"].to_list() == [2, 0, 0, 1, 0, 0]
    assert got["pair_ports"].to_list() == [2, 0, 0, 1, 0, 0]
    assert got["dest_sources"].to_list() == [1, 0, 0, 2, 0, 1]
    assert got["service_starts"].to_list() == [1, 0, 0, 2, 0, 1]
    assert counts(f.head(3), 1).equals(got.head(3))


def test_counts_do_not_cross_boundaries():
    f = pl.DataFrame(
        {
            "seq": range(3),
            "day": [3, 4, 3],
            "temporal": [0, 0, 1],
            "minute": [10, 11, 11],
            "src": [1] * 3,
            "dst": [9] * 3,
            "port": [80] * 3,
        }
    )
    assert sum(counts(f, 1).sum().row(0)) == 0


def test_development_guard():
    df = pl.DataFrame(
        {"temporal": [0, 1, 2], "day": [3, 4, 5], "label": ["BENIGN", "BENIGN", "X"]}
    )
    assert development(df)[1].tolist() == [True]
    with pytest.raises(ValueError):
        development(df.with_columns(pl.lit(7).alias("day")))
    with pytest.raises(ValueError):
        development(df.with_columns(pl.lit("X").alias("label")))


def test_selection_checks_each_seed():
    rows = [
        {
            "candidate": k,
            "seed": s,
            "target": t,
            "recall": 0.9 if k == "D-raw" else 0.6,
            "precision": 0.8,
            "matched_recall": 0.9,
            "fpr": 0.021 if k == "D-raw" and s == 123 else 0.01,
        }
        for k in CONFIGS
        for s in SEEDS
        for t in TARGETS
    ]
    assert "D-raw" not in policy(rows)["candidate"].to_list()
    with pytest.raises(ValueError):
        policy([dict(r, fpr=0.03) for r in rows])


def test_higher_cutoff_and_ties():
    cal = np.array([0.0, 0.2, 0.2, 0.2, 0.9])
    t = cutoff(cal, 0.25)
    assert t == 0.2 and flags(cal, t).sum() == 1


def test_hybrid_uses_only_prior_activity_in_bonus():
    names = CONFIGS["D-hybrid"][0]
    x = np.ones((256, len(names)))
    b = fit(x, names, "D-hybrid", 42)
    example = x[:3].copy()
    example[1, names.index("pair_starts")] = 10
    example[2, names.index("source_hosts")] = 100
    pred = predict(b, example)
    assert pred[0] == pred[2] < pred[1]
    assert not set(CONTEXT) & {"label", "src", "dst", "record", "day", "port"}


def test_integer_context_matrix():
    from vigil.improve import matrix

    frame = pl.DataFrame({name: [0, 1] for name in CONTEXT})
    x = matrix(frame, CONTEXT)
    assert x.dtype == np.float64
    assert x.sum() == len(CONTEXT)
