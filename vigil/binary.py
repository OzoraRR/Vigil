"""Phase 1.6 development experiment with fixed session partitions."""

import json
from pathlib import Path

import joblib
import numpy as np
import polars as pl
from sklearn.ensemble import (
    ExtraTreesClassifier,
    HistGradientBoostingClassifier,
    RandomForestClassifier,
)
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss

from vigil.phase_features import DIR
from vigil.selected import development_matrix, selected

OUT = DIR.parent / "binary_v1"
REPORT = Path(__file__).resolve().parents[1] / "docs/binary_results.json"


def candidates():
    for prefix, cls in [
        ("extra", ExtraTreesClassifier),
        ("forest", RandomForestClassifier),
    ]:
        for depth, leaf in [(24, 2), (32, 1)]:
            yield (
                f"{prefix}_{depth}",
                cls(
                    n_estimators=48,
                    max_depth=depth,
                    min_samples_leaf=leaf,
                    class_weight="balanced",
                    random_state=42,
                    n_jobs=4,
                ),
            )
    for leaves in [31, 63]:
        yield (
            f"boost_{leaves}",
            HistGradientBoostingClassifier(
                max_iter=100,
                max_leaf_nodes=leaves,
                early_stopping=False,
                random_state=42,
            ),
        )


def dataset(part):
    x, med = development_matrix("binary", part)
    frame = pl.read_parquet(DIR / f"{part}.parquet", columns=["binary", "family"])
    return x, med, (frame["binary"] == "ATTACK").to_numpy(), frame["family"].to_numpy()


def fit():
    OUT.mkdir(exist_ok=True)
    x, _med, y, _ = dataset("train")
    c, _, _, _ = dataset("calibration")
    v, _, _, _ = dataset("validation")
    for name, model in candidates():
        model.fit(x, y)
        joblib.dump(model, OUT / f"{name}.joblib")
        np.savez(
            OUT / f"{name}.npz",
            cal=model.predict_proba(c)[:, 1],
            val=model.predict_proba(v)[:, 1],
        )
        print(name, flush=True)


def calibrate(mapping, p):
    p = np.round(p, 10)
    if mapping is None:
        result = p
    elif isinstance(mapping, IsotonicRegression):
        result = mapping.predict(p)
    else:
        result = mapping.predict_proba(p[:, None])[:, 1]
    return np.round(result, 10)


def mappings(p, y):
    p = np.round(p, 10)
    return {
        "raw": None,
        "sigmoid": LogisticRegression(alpha=1e-4, tol=1e-10).fit(p[:, None], y),
        "isotonic": IsotonicRegression(out_of_bounds="clip").fit(p, y),
    }


def threshold(p, y, family, cap=0.02):
    """Maximize equal-family recall minus benign FPR, including whole ties."""
    weights = np.full(len(y), -1 / (~y).sum())
    groups = np.unique(family[y])
    for group in groups:
        mask = y & (family == group)
        weights[mask] = 1 / (len(groups) * mask.sum())
    order = np.argsort(-p)
    end = np.r_[np.diff(p[order]) != 0, True]
    allowed = np.cumsum(~y[order]) <= cap * (~y).sum()
    idx = np.flatnonzero(end & allowed)
    if not idx.size:
        raise ValueError("No nonempty gate within FPR budget")
    return float(p[order[idx[np.argmax(np.cumsum(weights[order])[idx])]]])


def metrics(pred, y, family):
    rates = {}
    for group in np.unique(family[y]):
        rates[group] = float(pred[y & (family == group)].mean())
    fpr = float(pred[~y].mean())
    macro = float(np.mean(list(rates.values())))
    return {
        "recall": float(pred[y].mean()),
        "precision": float(y[pred].mean()),
        "fp": int(pred[~y].sum()),
        "fn": int((~pred[y]).sum()),
        "fpr": fpr,
        "macro": macro,
        "score": macro - fpr,
        "families": rates,
    }


def predict(bundle, x):
    if bundle["features"] != selected("binary")[0]:
        raise ValueError("Feature order changed")
    clean = np.where(np.isfinite(x), x, bundle["medians"])
    raw = bundle["model"].predict_proba(clean)[:, 1]
    p = calibrate(bundle["mapping"], raw)
    return p, p >= bundle["threshold"]


def evaluate():
    _, _, cy, _ = dataset("calibration")
    v, med, y, f = dataset("validation")
    names, _ = selected("binary")
    results = {}
    best = -np.inf
    for name, _ in candidates():
        with np.load(OUT / f"{name}.npz") as stored:
            cal, raw = stored["cal"], stored["val"]
        maps = mappings(cal, cy)
        probs = {k: calibrate(m, raw) for k, m in maps.items()}
        quality = {
            k: {
                "brier": float(np.mean((p - y) ** 2)),
                "log_loss": float(log_loss(y, p)),
            }
            for k, p in probs.items()
        }
        method = min(quality, key=lambda k: quality[k]["brier"])
        p = probs[method]
        t = threshold(p, y, f)
        stats = metrics(p >= t, y, f)
        model = joblib.load(OUT / f"{name}.joblib")
        private = (v[:, names.index("src_scope_private")] == 1) & (
            v[:, names.index("dst_scope_private")] == 1
        )
        stress = v[~y].copy()
        for i, col in enumerate(names):
            if "_scope_" in col:
                stress[:, i] = int(col.endswith("_private"))
        shifted = calibrate(maps[method], model.predict_proba(stress)[:, 1])
        results[name] = {
            "quality": quality,
            "method": method,
            "threshold": t,
            "validation": stats,
            "default": metrics(p >= 0.5, y, f),
            "private_fpr": float((p[private & ~y] >= t).mean()),
            "stress_fpr": float((shifted >= t).mean()),
        }
        if stats["score"] > best:
            best = stats["score"]
            winner = name
            expected = p >= t
            bundle = {
                "model": model,
                "features": names,
                "medians": med,
                "threshold": t,
                "mapping": maps[method],
                "name": name,
                "method": method,
            }
    path = OUT / "gate.joblib"
    joblib.dump(bundle, path)
    restored = joblib.load(path)
    _, gate = predict(restored, v)
    np.testing.assert_array_equal(gate, expected)
    REPORT.write_text(
        json.dumps({"winner": winner, "results": results}, indent=2) + "\n"
    )
    print(winner, results[winner])


if __name__ == "__main__":
    fit()
    evaluate()
