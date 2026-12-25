import numpy as np
import polars as pl
import pytest

from vigil.windows import MODES, histories


@pytest.mark.parametrize("mode", MODES)
def test_windows_against_direct_scan(mode):
    # Unsorted rows, ties, repeated ports, distinct pair/day keys and boundaries.
    df = pl.DataFrame(
        {
            "start": [60, 65, 0, 60, 59, 50, 62, 61, 63, 360, 86400, 86403, 68, 69],
            "pair": [1, 1, 1, 1, 1, 1, 1, 2, 1, 1, 3, 3, 1, 1],
            "port": [8, 8, 8, 9, 8, 10, 8, 7, 8, 8, 8, 8, 9, 9],
        }
    )
    for (width, step), (actual, values) in zip(
        MODES[mode], histories(df, mode), strict=True
    ):
        assert actual == width
        for i, (t, key, _) in enumerate(df.rows()):
            end = t - t % step
            matched = [
                (x, p) for x, k, p in df.rows() if k == key and end - width <= x < end
            ]
            gaps = np.diff(sorted(x for x, _ in matched))
            expected = [
                len(matched),
                len({p for _, p in matched}),
                gaps.mean() if gaps.size else np.nan,
                gaps.std() if gaps.size else np.nan,
            ]
            np.testing.assert_allclose(values[i], expected, rtol=1e-5, equal_nan=True)


def test_minute_only():
    df = pl.DataFrame({"pair": [1] * 5, "port": [2] * 5, "start": [0, 0, 60, 120, 180]})
    for mode in ("sliding", "hopping", "hybrid", "tumbling"):
        assert not dict(histories(df, mode))[10][:, :2].any()
