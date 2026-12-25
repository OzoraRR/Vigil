"""Rebuild portable feature lists and aggregate validation evidence."""

import json
from pathlib import Path
from statistics import mean, median

import numpy as np
import polars as pl

from vigil.experiment import metrics
from vigil.selection import DIR, FAMS, IDS, PAIRS, SEEDS

EXPECTED = {"binary": 10, "family": 10, "anomaly": 16}
CAP = 0.02
TOL = {"binary": 0.002, "family": 0.001, "anomaly": 0.005}
REPORT = Path("docs/feature_sets.json")


def rank(branch, rows):
    summaries = []
    for key in sorted({r["candidate"] for r in rows}):
        subset = sorted(
            [r for r in rows if r["candidate"] == key], key=lambda r: r["seed"]
        )
        if [r["seed"] for r in subset] != list(SEEDS) or any(
            r["features"] != subset[0]["features"] for r in subset
        ):
            raise ValueError("Incomplete candidate or inconsistent feature order")
        worst = max(r.get("fpr", 0) for r in subset)
        summaries.append(
            {
                "name": key,
                "n": subset[0]["n"],
                "score": mean(r["objective"] for r in subset),
                "minimum": min(r["objective"] for r in subset),
                "worst_fpr": worst,
                "avg_recall": mean(r["recall"] for r in subset)
                if branch != "family"
                else None,
                "us": median(r["us"] for r in subset),
                "fit_s": median(r["fit_s"] for r in subset),
            }
        )
    eligible = [r for r in summaries if r["worst_fpr"] <= CAP]
    if not eligible:
        raise ValueError("No candidate under budget")
    best = max(r["score"] for r in eligible)
    winner = min(
        [r for r in eligible if r["score"] >= best - TOL[branch]],
        key=lambda r: (r["n"], -r["minimum"], -r["score"], r["name"]),
    )
    return winner, sorted(summaries, key=lambda r: -r["score"])


def report():
    spec = {
        "version": "phase1-v1",
        "scope": "CICIDS-2017 grouped validation only",
        "seeds": SEEDS,
        "cap": CAP,
        "tolerance": TOL,
        "branches": {},
    }
    val = pl.read_parquet(
        DIR / "validation.parquet",
        columns=["family", "binary", "label", "src_scope_private", "dst_scope_private"],
    )
    y = (val["binary"] == "ATTACK").to_numpy()
    actual = (
        val["family"]
        .filter(pl.Series(y))
        .replace_strict({k: i for i, k in enumerate(FAMS)}, return_dtype=pl.Int32)
        .to_numpy()
    )
    predictions = {}
    for branch, count in EXPECTED.items():
        rows = []
        for stage in ("confirm", "refine"):
            rows.extend(json.loads((DIR / f"{branch}_{stage}.json").read_text()))
        winner, summary = rank(branch, rows)
        if len(summary) != count:
            raise ValueError("Missing search results")
        key = winner["name"]
        chosen = [r for r in rows if r["candidate"] == key]
        print(branch, winner)
        first = next(r for r in chosen if r["seed"] == 42)
        names = first["features"]
        if set(names) & set(IDS):
            raise ValueError("Invalid predictor")
        predictions[branch] = np.load(DIR / f"{branch}_{key}.npy")
        item = {
            "candidate": key,
            "features": names,
            "context_bonus": PAIRS if first["bonus"] else [],
            "per_family_mean_recall": {
                k: mean(r["by_family"][k] for r in chosen) for k in FAMS
            },
            "comparison": summary,
        }
        if branch == "binary":
            item["stress_fpr_seed42"] = first.get("private_stress_fpr")
        if branch != "family":
            if metrics(y, predictions[branch])["tp"] != first["tp"]:
                raise ValueError("Stale predictions")
        else:
            if abs((predictions[branch] == actual).mean() - first["accuracy"]) > 1e-10:
                raise ValueError("Stale family predictions")
        spec["branches"][branch] = item
    b, a = predictions["binary"], predictions["anomaly"]
    family_ok = predictions["family"] == actual
    spec["validation_seed42"] = {
        "binary": metrics(y, b),
        "anomaly": metrics(y, a),
        "family_correct_given_true_attack": int(family_ok.sum()),
        "correct_after_binary_gate": int((b[y] & family_ok).sum()),
        "anomaly_only_tp": int((~b & a & y).sum()),
        "joint_misses": int((~b & ~a & y).sum()),
        "anomaly_only_fp": int((~b & a & ~y).sum()),
    }
    print(spec["validation_seed42"])
    private = (
        (val["src_scope_private"] * val["dst_scope_private"]).to_numpy().astype(bool)
    )
    spec["validation_seed42"]["observed_private_pair_fpr"] = float(
        b[private & ~y].mean()
    )
    labels = val["label"].to_numpy()[y]
    spec["subtype_seed42"] = {}
    for label in np.unique(labels):
        mask = labels == label
        spec["subtype_seed42"][label] = {
            "total": int(mask.sum()),
            "binary_hits": int(b[y][mask].sum()),
            "correct_family": int(family_ok[mask].sum()),
            "correct_after_gate": int((family_ok & b[y])[mask].sum()),
            "anomaly_hits": int(a[y][mask].sum()),
        }
    REPORT.write_text(json.dumps(spec, indent=2) + "\n")


if __name__ == "__main__":
    report()
