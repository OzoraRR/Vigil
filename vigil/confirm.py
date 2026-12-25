"""Confirm development candidates across seeds, without opening the test fold."""

import json
import resource
import sys

import numpy as np

from vigil.selection import ALL_CTX, CTX, DIR, PAIRS, SEEDS, evaluate, read_data


def confirmation(branch):
    screen = {
        r["candidate"]: r
        for r in json.loads((DIR / f"{branch}_screen.json").read_text())
    }
    data = read_data(branch, True)
    fields, train, _cal, val, _med, _yt, yv = data
    print("Training", train.shape, "validation", val.shape, flush=True)
    candidates = {k: r["features"] for k, r in screen.items()}
    if branch == "anomaly":
        candidates.update(
            {"context": ALL_CTX, "prior_minute": CTX[1], "long": CTX[5] + CTX[10]}
        )
        active = [
            "flow",
            "flow_bonus",
            "minute",
            "history",
            "no_scope",
            "no_rates",
            "context",
            "prior_minute",
            "long",
            "service_bonus",
        ]
    else:
        active = [
            "network",
            "service",
            "flow",
            "full",
            "compact12",
            "compact24",
            "compact40",
        ]
    rows = []
    for key in active:
        for seed in SEEDS:
            names = candidates[key]
            r, m = evaluate(branch, data, names, seed, key.endswith("bonus"))
            if key == "network" and seed == 42 and branch != "anomaly":
                ranking = [
                    k
                    for _, k in sorted(zip(m.feature_importances_, names), reverse=True)
                ]
                for n in [12, 24, 40]:
                    candidates["compact" + str(n)] = ranking[:n]
            if seed == 42:
                idx = [fields.index(k) for k in names]
                if branch == "anomaly":
                    s = -m.score_samples(val[:, idx])
                    if r["bonus"]:
                        pair = [fields.index(k) for k in PAIRS]
                        ref = np.maximum(np.percentile(train[:, pair], 99, axis=0), 1)
                        s += 0.15 * np.log1p((val[:, pair] / ref).max(axis=1))
                    pred = s > r["threshold"]
                else:
                    pred = m.predict(val[:, idx])
                    if branch == "binary" and any("_scope_" in k for k in names):
                        x = val[:, idx].copy()
                        for j, k in enumerate(names):
                            if "_scope_" in k:
                                x[:, j] = float(k.endswith("_private"))
                        r["private_stress_fpr"] = float(m.predict(x[yv < 0]).mean())
                np.save(DIR / f"{branch}_{key}.npy", pred)
            rows.append(dict(candidate=key, features=names, **r))
            print(
                key,
                seed,
                round(r["objective"], 5),
                round(r.get("fpr", 0), 5),
                round(r.get("recall", 0), 5),
                round(r["fit_s"], 2),
                flush=True,
            )
            (DIR / f"{branch}_confirm.json").write_text(json.dumps(rows, indent=2))
    print("peak MiB", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)


def refine(branch):
    """Compare compact service-only rankings to the topology-dependent screens."""
    screen = {
        r["candidate"]: r
        for r in json.loads((DIR / f"{branch}_screen.json").read_text())
    }
    data = read_data(branch, False)
    names = screen["service"]["features"]
    _, model = evaluate(branch, data, names, 42)
    order = [k for _, k in sorted(zip(model.feature_importances_, names), reverse=True)]
    del data
    candidates = {
        "portable12": order[:12],
        "portable24": order[:24],
        "portable40": order[:40],
    }
    data = read_data(branch, True)
    fields, _, _, val, _, _, _ = data
    rows = []
    for name, names in candidates.items():
        for seed in SEEDS:
            r, m = evaluate(branch, data, names, seed)
            if seed == 42:
                pred = m.predict(val[:, [fields.index(k) for k in names]])
                np.save(DIR / f"{branch}_{name}.npy", pred)
            rows.append(dict(candidate=name, features=names, **r))
            print(name, seed, r["objective"], r.get("fpr"), flush=True)
            (DIR / f"{branch}_refine.json").write_text(json.dumps(rows, indent=2))
    print("peak MiB", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)


def refine_anomaly():
    # Combine compact contextual families with packet statistics.
    screen = {
        r["candidate"]: r for r in json.loads((DIR / "anomaly_screen.json").read_text())
    }
    data = read_data("anomaly", True)
    fields, _, _, val, _, _, _ = data
    rows = []
    for name, base, context in [
        ("small_time", "basic", ALL_CTX),
        ("flow_time", "flow", ALL_CTX),
        ("service_time", "service", CTX[1] + CTX[5]),
        ("service_one", "service", CTX[1]),
        (
            "pair_time",
            "service",
            [k for k in ALL_CTX if k.startswith(("pair_", "service_"))],
        ),
        ("scope_time", "network", CTX[1] + CTX[5]),
    ]:
        names = screen[base]["features"] + context
        for seed in SEEDS:
            r, m = evaluate("anomaly", data, names, seed)
            if seed == 42:
                s = -m.score_samples(val[:, [fields.index(k) for k in names]])
                np.save(DIR / f"anomaly_{name}.npy", s > r["threshold"])
            rows.append(dict(candidate=name, features=names, **r))
            print(name, seed, r["objective"], r["fpr"], flush=True)
            (DIR / "anomaly_refine.json").write_text(json.dumps(rows, indent=2))
    print("peak MiB", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[2] == "refine":
        if sys.argv[1] == "anomaly":
            refine_anomaly()
        else:
            refine(sys.argv[1])
    else:
        confirmation(sys.argv[1])
