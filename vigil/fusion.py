"""Phase 1.9 validation-only decision fusion."""

import json

import joblib
import numpy as np
import polars as pl
from sklearn.model_selection import GroupKFold

from vigil import anomaly, binary, family
from vigil.selected import development_matrix

OUT = anomaly.DIR.parent / "fusion_v1"
REPORT = binary.REPORT.with_name("fusion_results.json")


def inputs():
    x, _, y, truth = binary.dataset("validation")
    b = joblib.load(binary.OUT / "gate.joblib")
    p, g = binary.predict(b, x)
    f = joblib.load(family.OUT / "family.joblib")
    frame = pl.read_parquet(anomaly.DIR / "validation.parquet", columns=f["features"])
    probs = family.predict(f, frame.to_numpy()[g])
    label = np.full(len(p), "", dtype=object)
    label[g] = f["model"].classes_[probs.argmax(1)]
    conf = np.zeros(len(p))
    conf[g] = probs.max(1)
    a = joblib.load(anomaly.OUT / "detector.joblib")
    z, _ = development_matrix("anomaly", "validation")
    s, h = anomaly.predict(a, z)
    return p, g, label, conf, s, h, y, truth


# Conservative grids. Higher binary evidence can compensate for low PCA error.
BINARY = (0, 0.02, 0.025, 0.03, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9)
CONF = (0, 0.8, 0.9, 0.95, 0.98, 0.99, 0.995, 0.999)
SUPPORT = (0, 0.005, 0.01, 0.015, 0.02, 0.025, 0.03, 0.04, 0.05, 0.06)


def tune(p, c, s, h, y, mode):
    """Keep every gated attack. Resolve equal FP counts by relaxing cutoffs."""
    if not y.any():
        return [0, 0, 0, 0]

    def floor(v, grid):
        return max(t for t in grid if t <= v.min(initial=1))

    base = floor(p[y & ~h], BINARY) if mode != "confidence" else 0
    conf = floor(c[y & ~h], CONF) if mode in ("confidence", "combined") else 0
    best = None
    for support in SUPPORT if mode in ("support", "combined") else (0,):
        weak = floor(p[y & ~h & (s < support)], BINARY) if support else base
        rule = [base, conf, support, weak]
        fp = int(apply_rule(p, c, s, h, rule)[~y].sum())
        if best is None or fp < best[0]:
            best = fp, rule
    # Remove redundant restrictions without changing training-set false positives.
    rule = best[1]
    for index, grid in [(1, CONF), (0, BINARY), (3, BINARY)]:
        for value in grid:
            candidate = rule.copy()
            candidate[index] = value
            if (
                value <= rule[index]
                and apply_rule(p, c, s, h, candidate)[~y].sum() == best[0]
            ):
                rule = candidate
                break
    return rule


def apply_rule(p, c, s, h, rule):
    base, conf, support, weak = rule
    return h | ((p >= base) & (c >= conf) & ((s >= support) | (p >= weak)))


def optimize(data, mode, train):
    p, g, l, c, s, h, y, _ = data
    rules = {}
    for name in np.unique(l[g]):
        m = train & g & (l == name)
        rules[name] = tune(p[m], c[m], s[m], h[m], y[m], mode)
    return rules


def decide(p, g, l, c, s, h, rules):
    """Produce disjoint attack and anomaly-only review queues."""
    attack = np.zeros_like(g)
    for name in np.unique(l[g]):
        m = g & (l == name)
        attack[m] = apply_rule(p[m], c[m], s[m], h[m], rules[name])
    return attack, h & ~g


def metrics(data, attack, review):
    _, g, l, _, _, _, y, t = data
    bot = attack & (l == "Botnet")
    actual = t == "Botnet"
    total = attack | review
    return {
        "fp": int((attack & ~y).sum()),
        "fn": int((~attack & y).sum()),
        "recall": float(attack[y].mean()),
        "fpr": float(attack[~y].mean()),
        "lost": int((g & y & ~attack).sum()),
        "bot_benign": int((bot & ~y).sum()),
        "bot_other": int((bot & y & ~actual).sum()),
        "bot_precision": float(actual[bot].mean()) if bot.any() else None,
        "bot_recall": float(bot[actual].mean()),
        "family_correct": int((attack & y & (l == t)).sum()),
        "review_fp": int((review & ~y).sum()),
        "recovered": int((review & y & ~g).sum()),
        "joint_misses": int((~total & y).sum()),
        "queue_fp": int((total & ~y).sum()),
        "queue_fpr": float(total[~y].mean()),
    }


def evaluate():

    data = inputs()
    p, g, l, _c, _s, h, y, _ = data
    groups = pl.read_parquet(anomaly.DIR / "validation.parquet", columns=["group"])[
        "group"
    ].to_numpy()
    folds = list(GroupKFold(5, shuffle=True, random_state=42).split(p, groups=groups))
    results = {}
    for key, attack in [
        ("gate", g),
        ("agreement", g & h),
        ("global_05", g & (p >= 0.5)),
    ]:
        results[key] = metrics(data, attack, h & ~g)
    policies = {}
    for mode in ("binary", "confidence", "support", "combined"):
        rules = optimize(data, mode, np.ones_like(g))
        attack, review = decide(*data[:6], rules)
        assert not (g & y & ~attack).any()
        cross = np.zeros_like(g)
        for train, valid in folds:
            mask = np.zeros_like(g)
            mask[train] = True
            local = optimize(data, mode, mask)
            cross[valid] = decide(*(a[valid] for a in data[:6]), local)[0]
        results[mode] = {
            **metrics(data, attack, review),
            "cross_check": metrics(data, cross, review),
            "rules": rules,
        }
        policies[mode] = rules
    eligible = [k for k in policies if results[k]["cross_check"]["lost"] == 0]
    winner = (
        min(eligible, key=lambda k: (results[k]["bot_benign"], results[k]["fp"]))
        if eligible
        else "gate"
    )
    rules = policies.get(winner, {name: [0, 0, 0, 0] for name in np.unique(l[g])})
    OUT.mkdir(exist_ok=True)
    path = OUT / "policy.json"
    path.write_text(json.dumps({"strategy": winner, "rules": rules}, indent=2) + "\n")
    attack, review = decide(*data[:6], json.loads(path.read_text())["rules"])
    replay = metrics(data, attack, review)
    if any(results[winner][key] != value for key, value in replay.items()):
        raise ValueError("Fusion policy replay mismatch")
    REPORT.write_text(
        json.dumps({"winner": winner, "results": results}, indent=2) + "\n"
    )
    print(winner, results[winner])


if __name__ == "__main__":
    evaluate()
