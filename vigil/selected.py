"""Load ordered Phase 1 feature contracts for subsequent model training."""

import json
from pathlib import Path

import numpy as np
import polars as pl

from vigil.partition import digest
from vigil.phase_features import DIR, SPLIT
from vigil.selection import PAIRS, clean, design

CONTRACT = Path(__file__).resolve().parents[1] / "docs/feature_sets.json"


def selected(branch, path=CONTRACT):
    spec = json.loads(path.read_text())
    if spec["version"] != "phase1-v1":
        raise ValueError("Unsupported feature contract")
    chosen = spec["branches"][branch]
    names = chosen["features"]
    allowed = set(design(names)["full"])
    if not names or len(names) != len(set(names)) or set(names) - allowed:
        raise ValueError("Invalid model fields")
    if chosen["context_bonus"] not in ([], PAIRS):
        raise ValueError("Invalid bonus")
    return names, chosen["context_bonus"]


def development_matrix(branch, part):
    """Yield imputed input and training medians. Never expose a test path."""
    if part not in ("train", "calibration", "validation"):
        raise ValueError("Development only")
    if (DIR / "split.sha256").read_text() != digest(SPLIT / "manifest.json"):
        raise ValueError("Feature cache belongs to another split")
    names, bonus = selected(branch)
    cols = list(dict.fromkeys(names + bonus))

    def load(k):
        pure = branch == "anomaly" and k != "validation"
        d = pl.scan_parquet(DIR / (k + ("_pure" if pure else "") + ".parquet"))
        if branch == "family":
            d = d.filter(pl.col("binary") == "ATTACK")
        return clean(d.select(cols).collect().to_numpy(order="fortran"))

    train = load("train")
    med = np.nanmedian(train, axis=0)
    if not np.isfinite(med).all():
        raise ValueError("Missing training reference")
    data = train if part == "train" else load(part)
    ix, jx = np.where(np.isnan(data))
    data[ix, jx] = med[jx]
    return data, med
