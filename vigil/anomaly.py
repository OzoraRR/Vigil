"""Phase 1.8 independent novelty scoring on frozen development partitions."""

import json

import joblib
import numpy as np
import polars as pl
from sklearn.cluster import MiniBatchKMeans
from sklearn.decomposition import PCA
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

from vigil import binary
from vigil.phase_features import DIR
from vigil.selected import development_matrix, selected
from vigil.selection import clean

OUT = DIR.parent / "anomaly_v1"
REPORT = binary.REPORT.with_name("anomaly_results.json")
RATES = (
    0.0001,
    0.00025,
    0.0005,
    0.001,
    0.002,
    0.003,
    0.004,
    0.005,
    0.006,
    0.0075,
    0.01,
    0.015,
    0.02,
)


def candidates():
    for size in (256, 1024, 4096, 16384):
        yield (
            f"if_{size}",
            IsolationForest(
                n_estimators=64, max_samples=size, n_jobs=3, random_state=42
            ),
        )
    for size in (10, 25, 32, 40):
        yield f"pca_{size}", PCA(n_components=size, svd_solver="covariance_eigh")
    for size in (16, 64, 128, 256, 512):
        yield (
            f"km_{size}",
            MiniBatchKMeans(
                n_clusters=size, batch_size=8192, n_init=3, random_state=42
            ),
        )


def scores(bundle, x):
    if bundle["features"] != selected("anomaly")[0]:
        raise ValueError("Anomaly feature contract changed")
    model = bundle["model"]
    x = clean(x)
    x = np.where(np.isnan(x), bundle["medians"], x)
    if isinstance(model, IsolationForest):
        return -model.score_samples(x)
    z = bundle["scaler"].transform(np.log1p(x))
    if isinstance(model, PCA):
        residual = z - model.inverse_transform(model.transform(z))
        return np.mean(residual**2, axis=1)
    return np.concatenate(
        [
            model.transform(block).min(axis=1)
            for block in np.array_split(z, 16)
            if len(block)
        ]
    )


def fit():
    OUT.mkdir(exist_ok=True)
    x, med = development_matrix("anomaly", "train")
    c, _ = development_matrix("anomaly", "calibration")
    v, _ = development_matrix("anomaly", "validation")
    z = np.log1p(x)
    scaler = StandardScaler(copy=False)
    scaler.fit_transform(z)
    for name, model in candidates():
        raw = isinstance(model, IsolationForest)
        model.fit(x if raw else z)
        bundle = {
            "model": model,
            "scaler": None if raw else scaler,
            "features": selected("anomaly")[0],
            "medians": med,
            "name": name,
        }
        joblib.dump(bundle, OUT / f"{name}.joblib")
        np.savez(OUT / f"{name}.npz", cal=scores(bundle, c), val=scores(bundle, v))
        print(name, flush=True)


def predict(bundle, x):
    s = scores(bundle, x)
    return s, s > bundle["threshold"]


def measure(flag, gate, y, groups):
    rates = {k: float(flag[mask].mean()) for k, mask in groups.items()}
    macro = float(np.mean(list(rates.values())))
    fpr = float(flag[~y].mean())
    union = float((flag | gate)[~y].mean())
    return {
        "families": rates,
        "macro": macro,
        "recall": float(flag[y].mean()),
        "fpr": fpr,
        "union_fpr": union,
        "additional_fp": int((flag & ~gate & ~y).sum()),
        "recovered": int((flag & ~gate & y).sum()),
        "objective": macro - fpr,
    }


def sweep(cal, val, gate, y, groups):
    if not np.isfinite(cal).all() or not np.isfinite(val).all():
        raise ValueError("Nonfinite anomaly score")
    for rate, t in zip(
        RATES, np.quantile(cal, 1 - np.array(RATES), method="higher"), strict=True
    ):
        yield {
            "rate": rate,
            "threshold": float(t),
            "cal_fpr": float((cal > t).mean()),
            **measure(val > t, gate, y, groups),
        }


def choose(rows):
    return max(
        (r for r in rows if r["union_fpr"] <= 0.02),
        key=lambda r: (r["objective"], -r["additional_fp"]),
        default=None,
    )


def evaluate():
    bx, _, y, f = binary.dataset("validation")
    _, gate = binary.predict(joblib.load(binary.OUT / "gate.joblib"), bx)
    groups = {k: y & (f == k) for k in np.unique(f[y])}
    labels = pl.read_parquet(DIR / "validation.parquet", columns=["label"])[
        "label"
    ].to_numpy()
    missed = y & ~gate
    results = {}
    winners = []
    for name, _ in candidates():
        with np.load(OUT / f"{name}.npz") as file:
            cal, val = file["cal"], file["val"]
        rows = list(sweep(cal, val, gate, y, groups))
        best = choose(rows)
        if best is not None:
            winners.append({"name": name, **best})
        diagnostics = [
            {
                "label": label,
                "score": float(score),
                "cal_tail": float((cal >= score).mean()),
                "flagged": bool(best and score > best["threshold"]),
            }
            for label, score in zip(labels[missed], val[missed], strict=True)
        ]
        results[name] = {"best": best, "misses": diagnostics, "grid": rows}
        print(
            name,
            best and (best["macro"], best["additional_fp"], best["recovered"]),
            flush=True,
        )
    winner = choose(winners)
    if not winner:
        raise ValueError("No feasible independent detector")
    bundle = joblib.load(OUT / (winner["name"] + ".joblib"))
    bundle["threshold"] = winner["threshold"]
    path = OUT / "detector.joblib"
    joblib.dump(bundle, path)
    x, _ = development_matrix("anomaly", "validation")
    actual, flags = predict(joblib.load(path), x)
    with np.load(OUT / (winner["name"] + ".npz")) as file:
        expected = file["val"]
    np.testing.assert_allclose(actual, expected)
    np.testing.assert_array_equal(flags, expected > winner["threshold"])
    REPORT.write_text(
        json.dumps({"winner": winner, "results": results}, indent=2) + "\n"
    )


if __name__ == "__main__":
    fit()
    evaluate()
