"""Development-only screening and full training confirmation for Phase 1.5."""

import json
import resource
import sys
from time import perf_counter

import numpy as np
import polars as pl
from sklearn.ensemble import ExtraTreesClassifier, IsolationForest
from sklearn.metrics import f1_score

from vigil.experiment import ENGINEERED, metrics
from vigil.improve import cutoff
from vigil.label_audit import FAMILIES
from vigil.partition import digest
from vigil.phase_features import CONTEXT, DIR, ENDPOINTS, FLOWS, SPLIT, WINDOWS

SEEDS = (42, 123, 2026)
FAMS = sorted(FAMILIES)
BASE = FLOWS + ENGINEERED
CTX = {w: [f"{k}_{w}m" for k in CONTEXT] for w in WINDOWS}
ALL_CTX = [name for names in CTX.values() for name in names]
PAIRS = ["pair_starts_1m", "pair_ports_1m"]
IDS = ["binary", "family", "label", "group", "fold"]


def design(fields):
    fields = [k for k in fields if k in ENDPOINTS]
    service = [k for k in fields if k.startswith(("proto_", "svc_", "dir_", "band_"))]
    scope = [k for k in fields if "_scope_" in k]
    full = BASE + service + scope + ALL_CTX
    return {
        "basic": FLOWS[:5],
        "flow": FLOWS,
        "derived": BASE,
        "service": BASE + service,
        "network": BASE + service + scope,
        "minute": BASE + CTX[1],
        "history": BASE + ALL_CTX,
        "short_service": BASE + service + CTX[1],
        "no_scope": BASE + service + ALL_CTX,
        "full": full,
        "no_rates": [k for k in full if k not in ENGINEERED],
    }


def clean(x):
    x = np.asarray(x, dtype=np.float32).copy()
    x[~np.isfinite(x) | (x < 0)] = np.nan
    return x


def prepare(train, cal, val):
    train, cal, val = map(clean, (train, cal, val))
    med = np.nanmedian(train, axis=0)
    med[~np.isfinite(med)] = 0
    for x in (train, cal, val):
        a, b = np.where(np.isnan(x))
        x[a, b] = med[b]
    return train, cal, val, med


def read_data(branch, full):
    if (DIR / "split.sha256").read_text() != digest(SPLIT / "manifest.json"):
        raise ValueError("Wrong split")
    pure = branch == "anomaly"
    arrays = []
    for i, part in enumerate(("train", "calibration", "validation")):
        file = DIR / (part + ("_pure" if pure and i != 2 else "") + ".parquet")
        df = pl.read_parquet(file)
        if df["fold"].unique().to_list() != [i]:
            raise ValueError("Fold mismatch")
        if pure and i < 2 and (df["binary"] != "BENIGN").any():
            raise ValueError("Contamination")
        if branch == "family":
            df = df.filter(pl.col("binary") == "ATTACK")
        if i == 0 and not full and not pure:
            # Fixed training sample per label. Preserve rare attacks during screening.
            df = pl.concat(
                [
                    f.sample(
                        n=min(f.height, 80000 if f["label"][0] == "BENIGN" else 22000),
                        seed=42,
                    )
                    for f in df.partition_by("label", maintain_order=True)
                ]
            )
        if i == 0:
            fields = [k for k in df.columns if k not in IDS]
        if i == 0 or i == 2:
            y = (
                df["family"]
                .fill_null("BENIGN")
                .replace_strict(
                    {"BENIGN": -1, **{k: j for j, k in enumerate(FAMS)}},
                    return_dtype=pl.Int32,
                )
                .to_numpy()
            )
            if i == 0:
                yt = y
            else:
                yv = y
        arrays.append(df.select(fields).to_numpy(order="fortran"))
        del df
    train, cal, val, med = prepare(*arrays)
    return fields, train, cal, val, med, yt, yv


def evaluate(branch, data, names, seed, bonus=False):
    fields, train, cal, val, _med, yt, yv = data
    ix = [fields.index(k) for k in names]
    t = perf_counter()
    if branch == "anomaly":
        model = IsolationForest(
            n_estimators=64, max_samples=256, n_jobs=3, random_state=seed
        )
        model.fit(train[:, ix])
        pair = [fields.index(k) for k in PAIRS]
        ref = (
            np.maximum(np.percentile(train[:, pair], 99, axis=0), 1) if bonus else None
        )

        def score(x):
            raw = -model.score_samples(x[:, ix])
            if bonus:
                raw += 0.15 * np.log1p((x[:, pair] / ref).max(axis=1))
            return raw

        threshold = cutoff(score(cal), 0.005)
    else:
        model = ExtraTreesClassifier(
            n_estimators=32,
            min_samples_leaf=2,
            max_depth=24,
            class_weight="balanced",
            n_jobs=4,
            random_state=seed,
        )
        model.fit(train[:, ix], yt if branch == "family" else yt >= 0)

        def score(x):
            if branch == "family":
                return model.predict(x[:, ix])
            return model.predict_proba(x[:, ix])[:, 1]

        threshold = 0.5
    fit_s = perf_counter() - t
    t = perf_counter()
    pred = score(val)
    us = (perf_counter() - t) * 1e6 / len(val)
    result = {
        "seed": seed,
        "fit_s": fit_s,
        "us": us,
        "n": len(set(names + (PAIRS if bonus else []))),
        "threshold": threshold,
        "bonus": bonus,
    }
    if branch == "family":
        result["objective"] = float(f1_score(yv, pred, average="macro"))
        result["accuracy"] = float((pred == yv).mean())
        good = pred == yv
    else:
        good = pred > threshold
        result.update(metrics(yv >= 0, good))
    result["by_family"] = {k: float(good[yv == j].mean()) for j, k in enumerate(FAMS)}
    if branch != "family":
        result["objective"] = float(np.mean(list(result["by_family"].values())))
    return result, model


def screen(branch):
    data = read_data(branch, False)
    fields, train, *_ = data
    valid = {
        k for k, a, b in zip(fields, train.min(axis=0), train.max(axis=0)) if a != b
    }
    candidates = design(fields)
    if branch == "anomaly":
        candidates.update(
            {
                "flow_bonus": FLOWS,
                "basic_bonus": FLOWS[:5],
                "derived_bonus": BASE,
                "service_bonus": candidates["service"],
            }
        )
    rows = []
    ranked = []
    for name in list(candidates) + (
        [] if branch == "anomaly" else ["top12", "top24", "top40"]
    ):
        if name.startswith("top"):
            candidates[name] = ranked[: int(name[3:])]
        names = [k for k in candidates[name] if k in valid]
        result, model = evaluate(branch, data, names, 42, name.endswith("bonus"))
        if name == "full" and branch != "anomaly":
            ranked = [
                k
                for _, k in sorted(zip(model.feature_importances_, names), reverse=True)
            ]
        rows.append(dict(candidate=name, features=names, **result))
        print(
            branch,
            name,
            len(names),
            round(result["objective"], 5),
            round(result.get("fpr", 0), 5),
            round(result["fit_s"], 2),
            flush=True,
        )
        (DIR / f"{branch}_screen.json").write_text(json.dumps(rows, indent=2))
    print("Peak MiB", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)


if __name__ == "__main__":
    screen(sys.argv[1])
