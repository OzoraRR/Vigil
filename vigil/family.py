"""Phase 1.7 attack-conditional family classification and binary routing audit."""

import json

import joblib
import numpy as np
import polars as pl
from sklearn.metrics import confusion_matrix, log_loss, precision_recall_fscore_support

from vigil import binary
from vigil.phase_features import DIR
from vigil.selected import development_matrix, selected
from vigil.selection import clean

OUT = DIR.parent / "family_v1"
REPORT = binary.REPORT.with_name("family_results.json")


def attacks(part):
    x, med = development_matrix("family", part)
    y = (
        pl.read_parquet(DIR / f"{part}.parquet", columns=["binary", "family"])
        .filter(pl.col("binary") == "ATTACK")["family"]
        .to_numpy()
    )
    return x, med, y


def candidates():
    yield from binary.candidates()
    for name, model in binary.candidates():
        if name.startswith("boost"):
            yield (
                name + "_reg",
                model.set_params(l2_regularization=2.0, learning_rate=0.05),
            )


def fit():
    OUT.mkdir(exist_ok=True)
    x, _, y = attacks("train")
    for name, model in candidates():
        model.fit(x, y)
        joblib.dump(model, OUT / f"{name}.joblib")
        print(name, flush=True)


def normalize(raw, maps):
    p = np.column_stack(
        [binary.calibrate(m, col) for m, col in zip(maps, raw.T, strict=True)]
    )
    sums = p.sum(axis=1, keepdims=True)
    return np.divide(p, sums, out=raw.copy(), where=sums > 0)


def predict(bundle, x):
    if bundle["features"] != selected("family")[0]:
        raise ValueError("Family feature order changed")
    x = clean(x)
    p = bundle["model"].predict_proba(np.where(np.isnan(x), bundle["medians"], x))
    return normalize(p, bundle["maps"])


def report(y, pred, classes):
    precision, recall, f1, count = precision_recall_fscore_support(
        y, pred, labels=classes, average=None, zero_division=0
    )
    return {
        "macro_f1": float(f1.mean()),
        "per_family": {
            k: {
                "precision": float(a),
                "recall": float(b),
                "f1": float(c),
                "support": int(d),
            }
            for k, a, b, c, d in zip(classes, precision, recall, f1, count, strict=True)
        },
        "confusion": confusion_matrix(y, pred, labels=["BENIGN", *classes]).tolist(),
    }


def audit(y, gate, assigned, classes):
    pred = np.full(len(y), "BENIGN", dtype=object)
    pred[gate] = assigned
    attack = y != "BENIGN"
    return {
        **report(y, pred, classes),
        "missed": int((attack & ~gate).sum()),
        "false_alarms": int((~attack & gate).sum()),
        "wrong_family": int((attack & gate & (pred != y)).sum()),
        "correct_attacks": int((attack & (pred == y)).sum()),
    }


def evaluate():
    cal, med, cy = attacks("calibration")
    val, _, vy = attacks("validation")
    bx, _, attack, f = binary.dataset("validation")
    np.testing.assert_array_equal(vy, f[attack])
    _, gate = binary.predict(joblib.load(binary.OUT / "gate.joblib"), bx)
    names, _ = selected("family")
    routed = pl.read_parquet(DIR / "validation.parquet", columns=names).to_numpy()[gate]
    truth = np.where(attack, f, "BENIGN")
    results = {}
    best = None
    for name, _ in candidates():
        model = joblib.load(OUT / f"{name}.joblib")
        classes = model.classes_
        columns = [
            binary.mappings(p, cy == k)
            for p, k in zip(model.predict_proba(cal).T, classes, strict=True)
        ]
        raw = model.predict_proba(val)
        target = vy[:, None] == classes
        quality = {}
        for method in columns[0]:
            maps = [col[method] for col in columns]
            p = normalize(raw, maps)
            quality[method] = {
                "brier": float(np.mean(np.sum((p - target) ** 2, axis=1))),
                "log_loss": float(log_loss(vy, p, labels=classes)),
                "macro_f1": report(vy, classes[p.argmax(1)], classes)["macro_f1"],
            }
        method = min(quality, key=lambda k: quality[k]["brier"])
        bundle = {
            "features": names,
            "model": model,
            "maps": [col[method] for col in columns],
            "method": method,
            "name": name,
            "medians": med,
        }
        independent = classes[normalize(raw, bundle["maps"]).argmax(1)]
        independent_stats = report(vy, independent, classes)
        rp = predict(bundle, routed)
        pipeline = audit(truth, gate, classes[rp.argmax(1)], classes)
        results[name] = {
            "method": method,
            "quality": quality,
            "independent": independent_stats,
            "pipeline": pipeline,
        }
        rank = (independent_stats["macro_f1"], -quality[method]["brier"])
        if best is None or rank > best:
            best = rank
            winner = bundle
            expected = rp
            missed_correct = int(((independent == vy) & ~gate[attack]).sum())
    path = OUT / "family.joblib"
    joblib.dump(winner, path)
    restored = predict(joblib.load(path), routed)
    np.testing.assert_allclose(restored, expected, atol=1e-9)
    np.testing.assert_array_equal(restored.argmax(1), expected.argmax(1))
    output = {
        "winner": winner["name"],
        "labels": ["BENIGN", *winner["model"].classes_],
        "missed_but_independently_correct": missed_correct,
        "results": results,
    }
    REPORT.write_text(json.dumps(output, indent=2) + "\n")
    print(winner["name"], missed_correct)


if __name__ == "__main__":
    fit()
    evaluate()
