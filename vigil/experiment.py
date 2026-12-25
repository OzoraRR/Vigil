"""Reproducible Sprint 2 runs. Use only trusted local Joblib artifacts."""

import json
from pathlib import Path
from time import perf_counter

import joblib
import numpy as np
import polars as pl
import sklearn
from sklearn.ensemble import IsolationForest

from vigil.scope import eligible
from vigil.splits import EXTRA, FIELDS, FLAGS, SEED, TIMEOUT

ENGINEERED = [
    "total_packets",
    "total_bytes",
    "packet_ratio",
    "byte_ratio",
    "avg_bytes",
    "pps",
    "bps",
]
BASE = [k for k in FIELDS if k not in {"bwd_max", "bwd_mean", "iat_max"}]
SETS = {
    "A": BASE[:13],
    "B": BASE,
    "C": list(FIELDS),
    "D": list(FIELDS | EXTRA),
    "E": BASE[:13] + ENGINEERED,
}
TARGET = 0.01
VERSION = "vigil-s2-v1"


def features(df):
    x = df.select(list(FIELDS | EXTRA))
    packets = pl.col("fwd_packets") + pl.col("bwd_packets")
    volume = pl.col("fwd_bytes") + pl.col("bwd_bytes")
    seconds = pl.col("duration_s")

    def ratio(a, b):
        return pl.when(b > 0).then(a / b).otherwise(None)

    return x.with_columns(
        packets.alias("total_packets"),
        volume.alias("total_bytes"),
        ratio(pl.col("fwd_packets"), packets).alias("packet_ratio"),
        ratio(pl.col("fwd_bytes"), volume).alias("byte_ratio"),
        ratio(volume, packets).alias("avg_bytes"),
        ratio(packets, seconds).alias("pps"),
        ratio(volume, seconds).alias("bps"),
    )


def matrix(frame, names):
    x = frame.select(names).to_numpy(order="c", writable=True)
    x[~np.isfinite(x) | (x < 0)] = np.nan
    return x


def fit_preprocess(x, names, log):
    if np.isnan(x).all(axis=0).any():
        raise ValueError("Feature without training observations")
    return {
        "names": names,
        "median": np.nanmedian(x, axis=0),
        "indicator": np.isnan(x).any(axis=0),
        "log": np.array(
            [log and k not in FLAGS | {"packet_ratio", "byte_ratio"} for k in names]
        ),
    }


def transform(x, prep):
    missing = np.isnan(x)
    out = np.where(missing, prep["median"], x)
    np.log1p(out, where=prep["log"], out=out)
    return np.column_stack([out, missing[:, prep["indicator"]]]).astype(np.float32)


def flags(scores, threshold):
    return scores > threshold


def metrics(y, p):
    tp, fp = int((p & y).sum()), int((p & ~y).sum())
    fn, tn = int(y.sum()) - tp, int((~y).sum()) - fp

    def div(a, b):
        return a / b if b else None

    return {
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "recall": div(tp, tp + fn),
        "fpr": div(fp, fp + tn),
        "precision": div(tp, tp + fp),
        "f1": div(2 * tp, 2 * tp + fp + fn),
    }


def score(bundle, x):
    return -bundle["model"].score_samples(transform(x, bundle["prep"]))


def train(x, split, names, log):
    train_x = x[split == 0]
    prep = fit_preprocess(train_x, names, log)
    model = IsolationForest(
        n_estimators=64, max_samples=256, random_state=SEED, n_jobs=2
    )
    model.fit(transform(train_x, prep))
    bundle = {"prep": prep, "model": model}
    cal = score(bundle, x[split == 1])
    threshold = float(np.quantile(cal, 1 - TARGET, method="higher"))
    bundle["threshold"] = threshold
    return bundle, float(flags(cal, threshold).mean())


def ranking(row):
    # Prefer feasible models, otherwise minimize observed excess FPR.
    return (
        max(0, row["fpr"] - TARGET),
        -row["recall"],
        row["fpr"],
        row["width"],
        row["id"],
    )


def search(frame, split, y, scenario):
    rows = []
    valid = split == 2
    for key, names in SETS.items():
        x = matrix(frame, names)
        for log in (False, True):
            start = perf_counter()
            bundle, cal_rate = train(x, split, names, log)
            fit_s = perf_counter() - start
            xv = x[valid]
            start = perf_counter()
            prediction = flags(score(bundle, xv), bundle["threshold"])
            elapsed = perf_counter() - start
            row = dict(
                scenario=scenario,
                id=key + ("-log" if log else "-raw"),
                width=bundle["model"].n_features_in_,
                threshold=bundle["threshold"],
                cal_fpr=cal_rate,
                fit_cal_s=round(fit_s, 3),
                us_per_row=round(1e6 * elapsed / len(xv), 3),
                **metrics(y[valid], prediction),
            )
            rows.append(row)
            print(
                scenario,
                row["id"],
                round(row["recall"], 4),
                round(row["fpr"], 4),
                flush=True,
            )
    return rows


def load_bundle(path, names):
    bundle = joblib.load(path)
    if (
        bundle["version"] != VERSION
        or bundle["prep"]["names"] != names
        or bundle["sklearn"] != sklearn.__version__
    ):
        raise ValueError("Incompatible model bundle")
    return bundle


def evaluate(folder, df, frame, scenario, choice):
    names = SETS[choice["id"][0]]
    split = df[scenario].to_numpy()
    x = matrix(frame, names)
    bundle, _ = train(x, split, names, choice["id"].endswith("log"))
    assert bundle["threshold"] == choice["threshold"]
    train_x = x[split == 0]
    units = {
        k: (
            "seconds"
            if k == "duration_s"
            else "flag"
            if k in FLAGS
            else "ratio"
            if k.endswith("ratio")
            else "export time unit"
            if "iat" in k or k in {"active_mean", "idle_mean"}
            else "packets/s"
            if k == "pps"
            else "bytes/s"
            if k == "bps"
            else "packets"
            if "packets" in k
            else "bytes"
        )
        for k in names
    }
    source = (folder / "source.sha256").read_text()
    model_id = f"{VERSION}-{scenario}-{choice['id']}-{source[:12]}"
    bundle.update(
        version=VERSION,
        model_id=model_id,
        sklearn=sklearn.__version__,
        units=units,
        source_sha256=source,
        seed=SEED,
        timeout=TIMEOUT,
        target=TARGET,
        quantile="higher",
        reference=np.nanpercentile(train_x, [5, 50, 95, 99], axis=0),
        percentiles=[5, 50, 95, 99],
    )
    path = folder / f"{scenario}.joblib"
    joblib.dump(bundle, path)
    probe = x[split == 2][:512]
    loaded = load_bundle(path, names)
    np.testing.assert_array_equal(score(bundle, probe), score(loaded, probe))
    summaries, by_class = [], []
    for number in [3, 4] if scenario == "temporal" else [3]:
        mask = split == number
        label = scenario if number == 3 else "supplement"
        part = df.filter(mask)
        scores = score(loaded, x[mask])
        threshold = loaded["threshold"]
        pred = flags(scores, threshold)
        y = (part["label"] != "BENIGN").to_numpy()
        summaries.append(dict(scenario=label, id=choice["id"], **metrics(y, pred)))
        scored = part.select("source", "record", "group", "label").with_columns(
            pl.Series("score", scores), pl.Series("flag", pred)
        )
        for row in (
            scored.group_by("label")
            .agg(pl.len().alias("n"), pl.col("flag").sum().alias("flagged"))
            .sort("label")
            .to_dicts()
        ):
            by_class.append(dict(scenario=label, **row))
        alerts = scored.filter(pl.col("flag")).select(
            "source",
            "record",
            "group",
            "score",
            pl.lit(threshold).alias("threshold"),
            (pl.col("score") - threshold).alias("margin"),
            pl.lit(model_id).alias("model_id"),
        )
        alerts.write_parquet(folder / f"{label}_alerts.parquet")
    return summaries, by_class


def run(folder):
    folder = Path(folder)
    df = pl.scan_parquet(folder / "flows.parquet").filter(eligible()).collect()
    frame = features(df)
    y = (df["label"] != "BENIGN").to_numpy()
    choices, validation, inventory = {}, [], []
    for scenario in ("temporal", "grouped"):
        split = df[scenario].to_numpy()
        for i, key in enumerate(
            ["train", "calibration", "validation", "test", "supplement", "excluded"]
        ):
            mask = split == i
            if mask.any():
                inventory.append(
                    {
                        "scenario": scenario,
                        "partition": key,
                        "normal": int((mask & ~y).sum()),
                        "attacks": int((mask & y).sum()),
                        "groups": df["group"].filter(mask).n_unique(),
                    }
                )
        results = search(frame, split, y, scenario)
        validation.extend(results)
        choices[scenario] = min(results, key=ranking)
    # Freeze both choices before accessing either set of test scores.
    pl.DataFrame(validation).write_csv(folder / "validation.csv")
    pl.DataFrame(inventory).write_csv(folder / "partitions.csv")
    (folder / "choices.json").write_text(json.dumps(choices, indent=2))
    summary, detail = [], []
    for scenario, choice in choices.items():
        s, d = evaluate(folder, df, frame, scenario, choice)
        summary.extend(s)
        detail.extend(d)
    pl.DataFrame(summary).write_csv(folder / "evaluation.csv")
    pl.DataFrame(detail).write_csv(folder / "labels.csv")
    return summary


if __name__ == "__main__":
    print(run("data/sprint2"))
