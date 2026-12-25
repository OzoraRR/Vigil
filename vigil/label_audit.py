"""Phase 1.2 CICIDS-2017 audit. Proposed evaluation targets only."""

import os
from pathlib import Path
from zipfile import ZipFile

import polars as pl

from vigil.review import verify_source
from vigil.scope import eligible

FAMILIES = {
    "DoS": ("DoS Hulk", "DoS GoldenEye", "DoS slowloris", "DoS Slowhttptest"),
    "DDoS": ("DDoS",),
    "Reconnaissance": ("PortScan",),
    "Brute Force": ("FTP-Patator", "SSH-Patator"),
    "Web Attack": (
        "Web Attack – Brute Force",
        "Web Attack – Sql Injection",
        "Web Attack – XSS",
    ),
    "Botnet": ("Bot",),
}


def targets(frame):
    frame = frame.filter(eligible())
    mapping = {label: family for family, labels in FAMILIES.items() for label in labels}
    if len(mapping) != sum(map(len, FAMILIES.values())) or "BENIGN" in mapping:
        raise ValueError("Overlapping target definitions")
    unknown = set(frame["label"].unique()) - {"BENIGN", *mapping}
    if unknown:
        raise ValueError("Missing or unrecognized label")
    return frame.with_columns(
        pl.when(pl.col("label") == "BENIGN")
        .then(pl.lit("BENIGN"))
        .otherwise(pl.lit("ATTACK"))
        .alias("binary"),
        pl.col("label")
        .replace_strict({"BENIGN": None, **mapping}, return_dtype=pl.String)
        .alias("family"),
    )


def reconcile(frame, archive):
    with ZipFile(archive) as z:
        files = [n for n in z.namelist() if n.lower().endswith(".csv")]
        if len(files) != 8 or {Path(n).name for n in files} != set(
            frame["source"].unique()
        ):
            raise ValueError("Unexpected archive inventory")
        for member in files:
            name = Path(member).name
            raw = z.read(member)
            if "WebAttacks" in name:
                raw = raw.decode("cp1252").encode()
            h = [
                k.strip() for k in raw.split(b"\n", 1)[0].decode("utf-8-sig").split(",")
            ]
            names = [
                "Flow Duration",
                "Total Fwd Packets",
                "Total Backward Packets",
                "Label",
            ]
            if len(h) != 85 or any(h.count(k) != 1 for k in names):
                raise ValueError("Unexpected source columns")
            cols = [h.index(k) for k in names]
            rows = pl.read_csv(
                raw,
                has_header=False,
                skip_rows=1,
                columns=sorted(cols),
                infer_schema=False,
            )
            rows.columns = [names[cols.index(i)] for i in sorted(cols)]
            rows = rows.with_row_index("record", offset=2).select(
                pl.col("record").cast(pl.Int64),
                pl.col("Label").str.strip_chars().alias("label"),
                *[
                    pl.col(k).str.strip_chars().cast(pl.Float64, strict=False).alias(v)
                    for k, v in zip(names, "dfb")
                ],
            )
            d, f, b = map(pl.col, "dfb")
            valid = (
                d.is_finite()
                & (d >= 0)
                & f.is_finite()
                & (f >= 0)
                & (f == f.floor())
                & b.is_finite()
                & (b >= 0)
                & (b == b.floor())
                & (f + b > 0)
            ).fill_null(False)
            accepted = rows.filter(valid).select("record", "label")
            saved = (
                frame.filter(pl.col("source") == name)
                .select("record", "label")
                .sort("record")
            )
            if not accepted.equals(saved):
                raise ValueError(f"Record or label mismatch in {name}")
            rejected = rows.filter(~valid)
            print(
                name,
                rows.height,
                accepted.height,
                rejected.height,
                rejected["label"].value_counts().rows(),
            )


def audit():
    base = Path("data/sprint2")
    archive = Path(
        os.environ.get(
            "VIGIL_CSV_ZIP", Path.home() / "Downloads/GeneratedLabelledFlows.zip"
        )
    )
    verify_source(archive, base)
    frame = pl.read_parquet(base / "flows.parquet")
    reconcile(frame, archive)
    print("Excluded", frame.filter(~eligible()).group_by("label").len().rows())
    data = targets(frame)
    if (
        data.height,
        data["label"].n_unique(),
        data["family"].drop_nulls().n_unique(),
    ) != (2_830_581, 13, 6):
        raise ValueError("Unexpected experimental inventory")
    out = Path("data/phase1")
    out.mkdir(parents=True, exist_ok=True)
    data.write_parquet(out / "flows.parquet")
    (out / "source.sha256").write_bytes((base / "source.sha256").read_bytes())
    for key in ["label", "binary", "family"]:
        print(
            key,
            data.group_by(key)
            .agg(pl.len(), pl.col("group").n_unique(), pl.col("day").unique().sort())
            .sort("len", descending=True)
            .rows(),
        )
    groups = data.group_by("group").agg(
        pl.col("binary").n_unique().alias("classes"), pl.len()
    )
    print(
        "Mixed groups and rows",
        groups.filter(pl.col("classes") > 1)
        .select(pl.len().alias("groups"), pl.col("len").sum())
        .row(0),
    )
    print(
        "Repeated fingerprints beyond first",
        data.height - data["fingerprint"].n_unique(),
    )


if __name__ == "__main__":
    audit()
