import json

import numpy as np
import polars as pl

from scripts.context_windows import WINDOWS, build, counts, query


def test_context_overlap_and_boundaries():
    frame = pl.DataFrame(
        [
            (100, 1, 2, 22, 6),
            (40, 1, 2, 22, 6),
            (41, 1, 2, 22, 17),
            (42, 1, 3, 22, 6),
            (43, 3, 2, 22, 6),
            (44, 2, 1, 22, 6),
            (39, 1, 2, 22, 6),
            (100, 1, 2, 22, 6),
            (101, 1, 2, 22, 6),
        ],
        schema=["start", "src", "dst", "port", "proto"],
        orient="row",
    )
    idx = build(frame)
    assert counts(idx, 60)[0].tolist() == [1, 3, 3, 4]
    msg = json.loads(query(idx, 0, WINDOWS, False, 61))
    assert msg["10"] is None
    assert msg["60"] == {"exact": 1, "src": 3, "dst": 3, "unique": 4, "partial": False}
    assert msg["300"]["partial"] and msg["300"]["unique"] == 5


def test_against_direct_scan():
    rng = np.random.default_rng(7)
    t, s, d, p, r = rng.integers([0] * 5, [4000, 4, 5, 3, 2], (150, 5)).T
    idx = build(pl.DataFrame({"start": t, "src": s, "dst": d, "port": p, "proto": r}))
    for w in WINDOWS:
        expected = []
        for i in range(len(t)):
            prior = (t >= t[i] - w) & (t < t[i])
            src = prior & (s == s[i])
            dst = prior & (d == d[i])
            exact = src & dst & (p == p[i]) & (r == r[i])
            expected.append([exact.sum(), src.sum(), dst.sum(), (src | dst).sum()])
        np.testing.assert_array_equal(counts(idx, w), expected)
