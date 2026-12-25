"""Sprint 2.1: validation-only temporal candidate selection and frozen replay."""

import json
import os
from pathlib import Path
from time import perf_counter

import joblib
import numpy as np
import polars as pl
import sklearn
from sklearn.ensemble import IsolationForest
from sklearn.metrics import average_precision_score, roc_auc_score

from vigil.context import CONTEXT, prepare_context
from vigil.experiment import (
    SETS,
    fit_preprocess,
    flags,
    metrics,
    transform,
)
from vigil.experiment import matrix as flow_matrix
from vigil.scope import require_scoped
from vigil.splits import FLAGS

BUDGET = 0.02
TARGETS = (0.001, 0.005, 0.01, 0.015, 0.02, 0.03, 0.05)
SEEDS = (42, 123, 2026)
D = SETS["D"]
# label: fields, trees, rows per tree, proportion of columns per tree
CONFIGS = {
    "D-raw": (D, 64, 256, 1.0),
    "D-deep": (D, 100, 1024, 1.0),
    "D-subspace": (D, 100, 512, 0.75),
    "context": (CONTEXT, 100, 512, 1.0),
    "D-context": (D + CONTEXT, 100, 512, 1.0),
    "D-hybrid": (D + CONTEXT, 64, 256, 1.0),
}
VERSION = "vigil-s2.1-v1"


def fit(train, names, key, seed):
    _, trees, sample, frac = CONFIGS[key]
    prep = fit_preprocess(train, names, False)
    x = transform(train, prep)
    model = IsolationForest(
        n_estimators=trees,
        max_samples=sample,
        max_features=frac,
        n_jobs=2,
        random_state=seed,
    )
    if key == "D-hybrid":
        # Model ordinary flow behavior independently of extreme activity bursts.
        x = x[:, : len(D)]
    model.fit(x)
    ref = np.nanpercentile(train, [5, 50, 95, 99], axis=0)
    return {
        "version": VERSION,
        "key": key,
        "model": model,
        "seed": seed,
        "prep": prep,
        "reference": ref,
        "sklearn": sklearn.__version__,
        "percentiles": [5, 50, 95, 99],
    }


def predict(bundle, x):
    z = transform(x, bundle["prep"])
    hybrid = bundle["key"] == "D-hybrid"
    raw = -bundle["model"].score_samples(z[:, : len(D)] if hybrid else z)
    if not hybrid:
        return raw
    # Compress the burst contribution. Reference counts come from Monday only.
    pos = [bundle["prep"]["names"].index(k) for k in ("pair_starts", "pair_ports")]
    ratio = z[:, pos] / np.maximum(bundle["reference"][-1, pos], 1)
    burst = np.log1p(ratio.max(axis=1))
    return raw + bundle.get("burst_weight", 0.15) * burst


def cutoff(cal, rate):
    return float(np.quantile(cal, 1 - rate, method="higher"))


def assess(cal, val, y):
    rows = []
    for target in TARGETS:
        t = cutoff(cal, target)
        rows.append(
            dict(
                target=target,
                threshold=t,
                cal_fpr=float((cal > t).mean()),
                **metrics(y, flags(val, t)),
            )
        )
    return rows


def development(df):
    require_scoped(df)
    if set(df["temporal"].unique()) != {0, 1, 2} or df["day"].max() > 6:
        raise ValueError("Development partitions only")
    split = df["temporal"].to_numpy()
    y = (df["label"] != "BENIGN").to_numpy()
    if y[split < 2].any():
        raise ValueError("Contaminated training or calibration")
    return split, y[split == 2]


def matrix(df, names):
    # A counts-only selection is integer, while the shared cleaner uses NaN.
    if names == CONTEXT:
        df = df.with_columns(pl.col(CONTEXT).cast(pl.Float64))
    return flow_matrix(df, names)


def measure(df, key, seed):
    split, y = development(df)
    names = CONFIGS[key][0]
    x = matrix(df, names)
    t = perf_counter()
    bundle = fit(x[split == 0], names, key, seed)
    cal = predict(bundle, x[split == 1])
    seconds = perf_counter() - t
    t = perf_counter()
    scores = predict(bundle, x[split == 2])
    usec = 1e6 * (perf_counter() - t) / len(scores)
    # Matched empirical FPR diagnostic only. Never export a validation-fitted threshold.
    matched = flags(scores, cutoff(scores[~y], BUDGET))
    common = {
        "candidate": key,
        "seed": seed,
        "fit_cal_s": seconds,
        "us_per_row": usec,
        "auc": float(roc_auc_score(y, scores)),
        "ap": float(average_precision_score(y, scores)),
        "matched_recall": float(matched[y].mean()),
        "matched_fpr": float(matched[~y].mean()),
    }
    rows = [dict(**common, **r) for r in assess(cal, scores, y)]
    return bundle, scores, rows


def search(df, folder):
    rows = []
    for key in CONFIGS:
        for seed in SEEDS:
            bundle, scores, result = measure(df, key, seed)
            rows.extend(result)
            print(
                key,
                seed,
                [(round(r["fpr"], 4), round(r["recall"], 4)) for r in result],
                flush=True,
            )
            if seed == 42:
                joblib.dump(bundle, folder / f"{key}.joblib")
                np.save(folder / f"{key}.npy", scores)
            pl.DataFrame(rows).write_csv(folder / "validation.csv")
    return rows


def policy(rows):
    """Rank only complete validation sweeps. Require every seed to pass the cap."""
    frame = pl.DataFrame(rows)
    assert frame.height == len(CONFIGS) * len(SEEDS) * len(TARGETS)
    assert frame.unique(["candidate", "target", "seed"]).height == frame.height
    summary = frame.group_by("candidate", "target").agg(
        pl.col("fpr").max().alias("worst_fpr"),
        pl.col("recall").mean().alias("mean_recall"),
        pl.col("recall").min().alias("worst_recall"),
        pl.col("precision").mean().alias("mean_precision"),
        pl.col("matched_recall").mean().alias("matched_recall"),
        pl.col("seed").n_unique().alias("seeds"),
    )
    valid = summary.filter(
        (pl.col("worst_fpr") <= BUDGET) & (pl.col("seeds") == len(SEEDS))
    )
    if valid.is_empty():
        raise ValueError("No configuration satisfies the validation FPR budget")
    ranked = valid.sort(
        ["mean_recall", "worst_recall", "worst_fpr", "candidate", "target"],
        descending=[True, True, False, False, False],
    )
    return ranked


def breakdown(labels, predictions, partition):
    return (
        pl.DataFrame({"label": labels, "flagged": predictions})
        .group_by("label")
        .agg(pl.len().alias("total"), pl.col("flagged").sum().alias("flagged"))
        .with_columns(pl.lit(partition).alias("partition"))
        .sort("label")
    )


def freeze(df, base, folder):
    rows = pl.read_csv(folder / "validation.csv").to_dicts()
    ranked = policy(rows)
    ranked.write_csv(folder / "eligible.csv")
    selected = ranked.row(0, named=True)
    key = selected["candidate"]
    winner = next(
        r
        for r in rows
        if r["candidate"] == key
        and r["target"] == selected["target"]
        and r["seed"] == 42
    )
    # Only load the models just generated in this run's private output directory.
    bundle = joblib.load(folder / f"{key}.joblib")
    names = bundle["prep"]["names"]
    assert names == CONFIGS[key][0] and bundle["seed"] == 42
    digest = (base / "source.sha256").read_text().strip()
    units = {
        k: (
            "prior-minute count"
            if k in CONTEXT
            else "seconds"
            if k == "duration_s"
            else "flag"
            if k in FLAGS
            else "export time unit"
            if "iat" in k or k in {"active_mean", "idle_mean"}
            else "packets"
            if "packets" in k
            else "bytes"
        )
        for k in names
    }
    model_id = f"{VERSION}-{key}-{selected['target']}-{digest[:12]}"
    bundle.update(
        model_id=model_id,
        source_sha256=digest,
        units=units,
        timeout=120,
        threshold=winner["threshold"],
        target=selected["target"],
        budget=BUDGET,
        quantile="higher",
        window_seconds=60,
        burst_weight=0.15 if key == "D-hybrid" else 0,
    )
    joblib.dump(bundle, folder / "selected.joblib")
    (folder / "frozen.json").write_text(
        json.dumps(
            {"model": model_id, "selected": selected, "validation": winner}, indent=2
        )
    )
    reloaded = joblib.load(folder / "selected.joblib")
    part = df.filter(pl.col("temporal") == 2)
    scores = np.load(folder / f"{key}.npy")
    np.testing.assert_allclose(
        predict(reloaded, matrix(part, names)), scores, rtol=0, atol=1e-12
    )
    cal = predict(reloaded, matrix(df.filter(pl.col("temporal") == 1), names))
    assert cutoff(cal, selected["target"]) == winner["threshold"]
    pred = flags(scores, winner["threshold"])
    assert metrics((part["label"] != "BENIGN").to_numpy(), pred)["tp"] == winner["tp"]
    breakdown(part["label"], pred, "validation").write_csv(
        folder / "validation_labels.csv"
    )
    return reloaded


def replay(df, folder, bundle):
    """Run once on previously viewed Friday after selecting the operating point."""
    require_scoped(df)
    assert df["day"].unique().to_list() == [7] and df[
        "temporal"
    ].unique().to_list() == [3]
    assert (
        json.loads((folder / "frozen.json").read_text())["model"] == bundle["model_id"]
    )
    x = matrix(df, bundle["prep"]["names"])
    s = predict(bundle, x)
    p = flags(s, bundle["threshold"])
    y = (df["label"] != "BENIGN").to_numpy()
    stats = metrics(y, p)
    pl.DataFrame([stats]).write_csv(folder / "historical.csv")
    breakdown(df["label"], p, "historical").write_csv(folder / "historical_labels.csv")
    df.select("source", "record", "group").with_columns(
        pl.Series("score", s),
        pl.lit(bundle["threshold"]).alias("threshold"),
        pl.lit(bundle["model_id"]).alias("model_id"),
        pl.Series("margin", s - bundle["threshold"]),
    ).filter(pl.col("margin") > 0).write_parquet(folder / "alerts.parquet")
    if p.any():
        idx = p.argmax()
        evidence = pl.DataFrame(
            {
                "feature": bundle["prep"]["names"],
                "observed": x[idx],
                **{
                    f"p{q}": v
                    for q, v in zip(bundle["percentiles"], bundle["reference"])
                },
            }
        )
        evidence.write_csv(folder / "example_evidence.csv")
    return stats


def save_curves(df, folder, choice):
    from sklearn.metrics import precision_recall_curve, roc_curve

    _, y = development(df)
    points = []
    for key in dict.fromkeys(["D-raw", choice]):
        scores = np.load(folder / f"{key}.npy")
        fpr, tpr, _ = roc_curve(y, scores)
        precision, recall, _ = precision_recall_curve(y, scores)
        for curve, a, b in [("ROC", fpr, tpr), ("PR", recall, precision)]:
            subset = np.unique(np.linspace(0, len(a) - 1, min(len(a), 1200), dtype=int))
            points.append(
                pl.DataFrame(
                    {
                        "curve": [curve] * len(subset),
                        "candidate": [key] * len(subset),
                        "x": a[subset],
                        "y": b[subset],
                    }
                )
            )
    pl.concat(points).write_csv(folder / "curves.csv")


def finish(df, base, archive, folder):
    from vigil.splits import check_split

    bundle = freeze(df, base, folder)
    save_curves(df, folder, bundle["key"])
    prepare_context(base, archive, folder / "friday.parquet", holdout=True)
    friday = pl.read_parquet(folder / "friday.parquet")
    cols = ["group", "fingerprint", "temporal", "label", "day"]
    combined = pl.concat([df.select(cols), friday.select(cols)])
    check_split(
        *[combined[k].to_numpy() for k in cols[:3]],
        (combined["label"] != "BENIGN").to_numpy(),
        combined["day"].to_numpy(),
    )
    stats = replay(friday, folder, bundle)
    print("Historical replay:", stats)
    return stats


def run(archive, base, folder):
    folder.mkdir(parents=True, exist_ok=False)
    prepare_context(base, archive, folder / "dev.parquet")
    df = pl.read_parquet(folder / "dev.parquet")
    search(df, folder)
    finish(df, base, archive, folder)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path("data/sprint21/r1"))
    parser.add_argument("--base", type=Path, default=Path("data/sprint2"))
    parser.add_argument(
        "--archive",
        type=Path,
        default=Path(
            os.environ.get(
                "VIGIL_CSV_ZIP", Path.home() / "Downloads/GeneratedLabelledFlows.zip"
            )
        ),
    )
    args = parser.parse_args()
    run(args.archive, args.base, args.out)
