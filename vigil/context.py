"""Context from earlier start-time buckets. Local, offline CICIDS-2017 only."""

from pathlib import Path
from zipfile import ZipFile

import polars as pl

from vigil.review import verify_source
from vigil.scope import eligible

CONTEXT = [
    "source_starts",
    "source_hosts",
    "source_ports",
    "dest_starts",
    "dest_sources",
    "pair_starts",
    "pair_ports",
    "service_starts",
]
KEYS = ["src", "dst", "port"]


def counts(frame, minutes):
    """Count starts in [minute - minutes, minute), never crossing a partition or day."""
    result = frame.select("seq", "day", "temporal", "minute", *KEYS)
    for keys, expr in [
        (
            ["src"],
            [
                pl.len().alias("source_starts"),
                pl.col("dst").n_unique().alias("source_hosts"),
                pl.col("port").n_unique().alias("source_ports"),
            ],
        ),
        (
            ["dst"],
            [
                pl.len().alias("dest_starts"),
                pl.col("src").n_unique().alias("dest_sources"),
            ],
        ),
        (
            ["src", "dst"],
            [
                pl.len().alias("pair_starts"),
                pl.col("port").n_unique().alias("pair_ports"),
            ],
        ),
        (["dst", "port"], [pl.len().alias("service_starts")]),
    ]:
        by = ["temporal", "day", *keys]
        buckets = (
            frame.sort("minute")
            .group_by_dynamic(
                "minute",
                every="1i",
                period=f"{minutes}i",
                closed="left",
                label="right",
                group_by=by,
                start_by="datapoint",
            )
            .agg(expr)
        )
        result = result.join(
            buckets, on=[*by, "minute"], how="left", maintain_order="left"
        )
    return result.select(CONTEXT).fill_null(0)


def join_endpoints(df, archive):
    pieces = []
    with ZipFile(archive) as z:
        for member in sorted(z.namelist()):
            name = Path(member).name
            if (
                not member.endswith(".csv")
                or name not in df["source"].unique().to_list()
            ):
                continue
            raw = z.read(member)
            if "WebAttacks" in name:
                raw = raw.decode("cp1252").encode()
            cols = pl.read_csv(
                raw,
                has_header=False,
                skip_rows=1,
                columns=[1, 3, 4],
                infer_schema=False,
            )
            cols.columns = KEYS
            pieces.append(
                cols.with_row_index("record", offset=2).with_columns(
                    pl.lit(name).alias("source"),
                    pl.col("record").cast(pl.Int64),
                    pl.col(KEYS).str.strip_chars().hash(seed=42),
                )
            )
    keys = pl.concat(pieces)
    enriched = df.select("record", "source", "day", "temporal", "start").join(
        keys, on=["source", "record"], how="left", validate="1:1", maintain_order="left"
    )
    assert not sum(enriched.null_count().row(0))
    return enriched


def add_context(df, archive):
    enriched = join_endpoints(df, archive)
    return df.hstack(
        counts(
            enriched.with_row_index("seq").with_columns(
                (pl.col("start") // 60).alias("minute")
            ),
            1,
        )
    )


def prepare_context(base, archive, out, holdout=False):
    verify_source(archive, base)
    part = pl.col("temporal")
    subset = (
        pl.scan_parquet(base / "flows.parquet")
        .filter(eligible())
        .filter(part == 3 if holdout else part < 3)
        .collect()
    )
    df = add_context(subset, archive)
    df.write_parquet(out)
    print(df.shape)
