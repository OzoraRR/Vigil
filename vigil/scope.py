"""D26 applies to experiments, never to live or unlabeled inference."""

import polars as pl

EXCLUDED = ("Heartbleed", "Infiltration")


def eligible():
    # Keep missing labels visible to validation rather than silently dropping them.
    return ~pl.col("label").is_in(EXCLUDED).fill_null(False)


def require_scoped(frame):
    if frame["label"].is_in(EXCLUDED).any():
        raise ValueError(
            "Excluded labels in experiment cache. Rebuild from filtered flows."
        )
