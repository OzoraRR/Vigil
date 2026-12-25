import numpy as np
import polars as pl
import pytest

from vigil.phase_features import endpoint_features, history
from vigil.selection import design, prepare


def test_metadata_and_port_ambiguity():
    x = pl.DataFrame(
        {
            "src": ["10.0.0.1"] * 6,
            "dst": ["192.168.0.1"] * 6,
            "sport": [53000, 443, 443, 443, 53, 0],
            "port": [443, 53000, 22, 443, 51500, 0],
            "proto": [6, 6, 6, 6, 17, 1],
        }
    )
    e = endpoint_features(x)
    for name in ("svc", "dir", "src_scope", "dst_scope", "band", "proto"):
        assert (
            e.select(pl.sum_horizontal(pl.col(f"^{name}_.*$"))).to_series() == 1
        ).all()
    assert e["svc_web"].to_list() == [1, 1, 0, 1, 0, 0]
    assert e["dir_ambiguous"].to_list() == [0, 0, 1, 1, 0, 0]
    assert e["svc_ambiguous"][2] and e["svc_dns"][4] and e["svc_na"][5]
    assert e["src_scope_private"].sum() == 6


@pytest.mark.parametrize("w", [1, 5, 10])
def test_context_matches_brute_force(w):
    rows = [
        (0, 3, 10, 1, 2, 53),
        (0, 3, 1, 1, 2, 53),
        (0, 3, 10, 1, 2, 80),
        (0, 3, 9, 1, 3, 80),
        (0, 3, 11, 1, 2, 53),
        (1, 3, 9, 1, 2, 53),
        (0, 4, 9, 1, 2, 53),
        (0, 3, 5, 1, 2, 53),
        (0, 3, 9, 4, 2, 53),
    ]
    df = pl.DataFrame(
        rows, schema=["fold", "day", "start", "src", "dst", "port"], orient="row"
    ).with_columns(pl.col("start") * 60)
    output = history(df)
    for i, (fold, day, t, a, b, p) in enumerate(rows):
        q = [
            (s, d, k)
            for f, y, m, s, d, k in rows
            if f == fold and y == day and t - w <= m < t
        ]
        expected = {
            "source_starts": sum(s == a for s, d, k in q),
            "source_hosts": len({d for s, d, k in q if s == a}),
            "source_ports": len({k for s, d, k in q if s == a}),
            "dest_starts": sum(d == b for s, d, k in q),
            "dest_sources": len({s for s, d, k in q if d == b}),
            "pair_starts": sum(s == a and d == b for s, d, k in q),
            "pair_ports": len({k for s, d, k in q if s == a and d == b}),
            "service_starts": sum(d == b and k == p for s, d, k in q),
        }
        for k, v in expected.items():
            assert output[f"{k}_{w}m"][i] == v


def test_train_only_median():
    a, b, c, m = prepare([[1], [3], [np.inf]], [[100], [np.nan]], [[999], [-1]])
    assert a[2, 0] == b[1, 0] == c[1, 0] == m[0] == 2


def test_predictor_exclusions():
    forbidden = {
        "fold",
        "label",
        "family",
        "binary",
        "day",
        "record",
        "src",
        "dst",
        "port",
        "start",
        "source",
        "fingerprint",
        "group",
    }
    assert not forbidden.intersection(design(list(forbidden))["full"])


def test_selection_rejects_unstable_fpr_and_missing_seeds():
    from vigil.feature_report import rank

    rows = [
        {
            "candidate": k,
            "seed": seed,
            "features": ["duration_s"],
            "n": 1,
            "fit_s": 1,
            "us": 2,
            "objective": score,
            "recall": score,
            "fpr": 0.03 if k == "bad" and seed == 123 else 0.01,
        }
        for k, score in [("bad", 0.99), ("good", 0.96)]
        for seed in (42, 123, 2026)
    ]
    assert rank("binary", rows)[0]["name"] == "good"
    with pytest.raises(ValueError):
        rank("binary", rows[:-1])


def test_evaluation_guard():
    from vigil.selected import development_matrix

    with pytest.raises(ValueError):
        development_matrix("binary", "test")


def test_saved_feature_contract():
    from vigil.selected import selected

    for branch, size in [("binary", 40), ("family", 24), ("anomaly", 60)]:
        names, bonus = selected(branch)
        assert len(names) == size
        assert not bonus
        assert not set(names) & {
            "binary",
            "family",
            "group",
            "label",
            "fold",
            "source",
            "record",
            "day",
            "start",
            "port",
            "src",
            "dst",
        }
        if branch != "binary":
            assert not any("_scope_" in k for k in names)
