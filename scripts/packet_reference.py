"""Recompute the versioned benign packet reference using the locked training fold."""

import json

import polars as pl

from vigil.bundle import manifest
from vigil.partition import ROOT, digest, fit_rows


def reference():
    folder = ROOT / "split_v1"
    path = folder / "train.parquet"
    split = folder / "manifest.json"
    spec = manifest()
    if (
        digest(split) != spec["split"]
        or digest(path)
        != json.loads(split.read_text())["partitions"]["train"]["sha256"]
    ):
        raise ValueError("Training partition differs from the model lock")
    train = pl.read_parquet(
        path, columns=["fold", "group", "binary", "fwd_packets", "bwd_packets"]
    )
    if train["fold"].unique().to_list() != [0]:
        raise ValueError("Training only")
    benign = fit_rows(train, "anomaly")
    counts = benign["fwd_packets"] + benign["bwd_packets"]
    return {
        "version": spec["version"],
        "split": spec["split"],
        "rows": len(counts),
        "median": counts.median(),
        "p95": counts.quantile(0.95, "linear"),
    }


if __name__ == "__main__":
    print(json.dumps(reference(), indent=2))
