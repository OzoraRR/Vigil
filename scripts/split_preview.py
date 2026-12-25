"""Read-only Phase 1.3 feasibility preview, not a frozen split."""

import numpy as np
import polars as p

from vigil.scope import require_scoped


def main():
    d = p.read_parquet(
        "data/phase1/flows.parquet",
        columns=[
            "group",
            "day",
            "label",
            "family",
            "fingerprint",
            "binary",
            "temporal",
            "grouped",
        ],
    )
    require_scoped(d)
    assert d.height == 2_830_581
    g = (
        d.group_by("group")
        .agg(
            p.col("day").first(),
            p.col("label")
            .filter(p.col("binary") == "ATTACK")
            .first()
            .fill_null("BENIGN")
            .alias("stratum"),
            (p.col("binary").n_unique() > 1).alias("mixed"),
            p.col("family").drop_nulls().n_unique().alias("nf"),
        )
        .sort("day", "stratum", "mixed", "group")
    )
    assert g["nf"].max() == 1
    rng = np.random.default_rng(42)
    s = np.full(g["group"].max() + 1, -1, dtype=np.int8)
    for f in g.partition_by(["day", "stratum", "mixed"], maintain_order=True):
        ids = rng.permutation(f["group"].to_numpy())
        sizes = np.array([0.6, 0.1, 0.15, 0.15]) * len(ids)
        counts = np.floor(sizes).astype(int)
        counts[
            np.argsort(-(sizes - counts), kind="stable")[: len(ids) - sum(counts)]
        ] += 1
        s[ids] = np.repeat(np.arange(4), counts)
    d = d.with_columns(p.Series("trial", s[d["group"].to_numpy()]))
    assert d["trial"].min() == 0
    for k in ["group", "fingerprint"]:
        print(
            k,
            d.group_by(k)
            .agg(p.col("trial", "temporal", "grouped").n_unique())
            .select((p.exclude(k) > 1).sum())
            .rows(),
        )
    print(
        d.group_by("trial")
        .agg(
            p.len(),
            p.col("group").n_unique(),
            (p.col("binary") == "ATTACK").sum(),
            p.col("family").drop_nulls().n_unique(),
            p.col("label").n_unique(),
        )
        .sort("trial")
        .rows()
    )
    print(
        d.filter(p.col("label") == "Web Attack – Sql Injection")
        .group_by("trial")
        .agg(p.len(), p.col("group").n_unique())
        .sort("trial")
        .rows()
    )
    print(
        d.join(
            g.filter(p.col("stratum") == "BENIGN").select("group"),
            on="group",
            how="semi",
        )
        .group_by("trial")
        .len()
        .sort("trial")
        .rows()
    )


if __name__ == "__main__":
    main()
