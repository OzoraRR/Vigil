"""Read-only Phase 1.10 benchmark with pinned artifacts and isolated history."""

import json

import joblib
import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score

from vigil import anomaly, binary, family, fusion
from vigil.partition import digest
from vigil.phase_features import SPLIT, partition_tables
from vigil.selected import CONTRACT
from vigil.selection import clean

REPORT = CONTRACT.with_name("evaluation_results.json")
PATHS = [
    SPLIT / "manifest.json",
    binary.OUT / "gate.joblib",
    family.OUT / "family.joblib",
    anomaly.OUT / "detector.joblib",
    fusion.OUT / "policy.json",
    CONTRACT,
]


def verify():
    lock = json.loads(CONTRACT.with_name("evaluation_lock.json").read_text())
    if {p.name: digest(p) for p in PATHS} != lock:
        raise ValueError("Frozen artifacts changed")
    manifest = json.loads(PATHS[0].read_text())
    for name, part in manifest["partitions"].items():
        if digest(SPLIT / f"{name}.parquet") != part["sha256"]:
            raise ValueError("Partition changed")
    return manifest


def performance(y, pred):
    tp = int((pred & y).sum())
    fp = int((pred & ~y).sum())
    fn = int((~pred & y).sum())
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": int((~pred & ~y).sum()),
        "precision": tp / max(1, tp + fp),
        "recall": tp / max(1, tp + fn),
        "fpr": fp / max(1, int((~y).sum())),
        "f1": 2 * tp / max(1, 2 * tp + fp + fn),
    }


def score(frame, b, f, a, rules):
    def matrix(bundle):
        return clean(frame.select(bundle["features"]).to_numpy())

    p, g = binary.predict(b, matrix(b))
    fx = matrix(f)
    classes = f["model"].classes_
    routed = family.predict(f, fx[g])
    l = np.full(len(g), "", dtype=object)
    c = np.zeros(len(g))
    l[g] = classes[routed.argmax(1)]
    c[g] = routed.max(1)
    s, h = anomaly.predict(a, matrix(a))
    attack, review = fusion.decide(p, g, l, c, s, h, rules)
    # Labels enter only after routing and fusion. Independent D29 diagnostic below.
    y = (frame["binary"] == "ATTACK").to_numpy()
    t = np.where(y, frame["family"].to_numpy(), "BENIGN")
    independent = classes[family.predict(f, fx[y]).argmax(1)]
    details = fusion.metrics((p, g, l, c, s, h, y, t), attack, review)
    labels = frame["label"].to_numpy()
    return {
        "flows": len(g),
        "attacks": int(y.sum()),
        "binary": {
            **performance(y, g),
            "auc": float(roc_auc_score(y, p)),
            "average_precision": float(average_precision_score(y, p)),
            "brier": float(np.mean((p - y) ** 2)),
        },
        "anomaly": anomaly.measure(h, g, y, {k: t == k for k in classes}),
        "family_order": ["BENIGN", *classes],
        "independent": family.report(t[y], independent, classes),
        "routed": family.audit(t, g, l[g], classes),
        "final_family": family.audit(t, attack, l[attack], classes),
        "fusion": details,
        "alerts": performance(y, attack),
        "queue": performance(y, attack | review),
        "by_label": {
            k: {
                "count": int((labels == k).sum()),
                "gate_miss": int(((labels == k) & ~g).sum()),
                "lost": int(((labels == k) & g & ~attack).sum()),
                "joint_miss": int(((labels == k) & ~(attack | review)).sum()),
            }
            for k in np.unique(labels[y])
        },
    }


def run():
    manifest = verify()
    models = [joblib.load(p) for p in PATHS[1:4]]
    policy = json.loads(PATHS[4].read_text())
    expected = json.loads(fusion.REPORT.read_text())["results"][policy["strategy"]]
    results = {}
    for name, _, frame in partition_tables(("validation", "test")):
        row = score(frame, *models, policy["rules"])
        part = manifest["partitions"][name]
        if row["flows"] != part["rows"] or row["attacks"] != part["attacks"]:
            raise ValueError("Population mismatch")
        if name == "validation" and any(
            expected[k] != v for k, v in row["fusion"].items()
        ):
            raise ValueError("Validation replay changed")
        results[name] = row
        print(name, row["fusion"], flush=True)
    REPORT.write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    run()
