"""Frozen CICIDS-2017 grouped experiment. Keep historical split columns separate."""

import json
from hashlib import file_digest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import polars as pl

from vigil.label_audit import targets
from vigil.scope import require_scoped

NAMES = ("train", "calibration", "validation", "test")
RATIOS = (60, 10, 15, 15)
SEED = 42
COVERAGE = (13, 6)
ROOT = Path("data/phase1")
KEYS = ["source", "record", "group", "day", "fingerprint", "label", "binary", "family"]
EXPECTED = [
    (1697310, 1099382, 334524, 1338835),
    (283251, 183228, 55896, 223392),
    (425311, 274848, 83449, 335838),
    (424709, 274841, 83730, 334988),
]


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def check_overlap(frame):
    for key in ("group", "fingerprint"):
        if (
            frame.group_by(key)
            .agg(pl.col("fold").n_unique())
            .filter(pl.col("fold") > 1)
            .height
        ):
            raise ValueError(f"Cross-partition {key}")


def assign(frame):
    require_scoped(frame)
    if (
        any(frame.select(KEYS[:-1]).null_count().row(0))
        or frame.select("source", "record").is_duplicated().any()
    ):
        raise ValueError("Missing fields or repeated source record")
    y = frame.select("label", "binary", "family")
    if not targets(y).equals(y):
        raise ValueError("Incorrect targets")
    g = (
        frame.group_by("group")
        .agg(
            pl.col("day").first(),
            pl.col("day").n_unique().alias("days"),
            pl.col("label")
            .filter(pl.col("binary") == "ATTACK")
            .first()
            .fill_null("BENIGN")
            .alias("stratum"),
            (pl.col("binary").n_unique() > 1).alias("mixed"),
            pl.col("label")
            .filter(pl.col("binary") == "ATTACK")
            .n_unique()
            .alias("attacks"),
        )
        .sort("day", "stratum", "mixed", "group")
    )
    if g["days"].max() != 1 or g["attacks"].max() > 1:
        raise ValueError("Ambiguous session stratum")
    rng = np.random.default_rng(SEED)
    blocks = []
    for part in g.partition_by(["day", "stratum", "mixed"], maintain_order=True):
        ids = rng.permutation(part["group"].to_numpy())
        sizes = np.array(RATIOS) / 100 * len(ids)
        counts = np.floor(sizes).astype(int)
        counts[
            np.argsort(-(sizes - counts), kind="stable")[: len(ids) - sum(counts)]
        ] += 1
        blocks.append(
            pl.DataFrame(
                {"group": ids, "fold": np.repeat(np.arange(4, dtype=np.uint8), counts)}
            )
        )
    out = frame.join(
        pl.concat(blocks), on="group", how="left", validate="m:1", maintain_order="left"
    )
    if out["fold"].null_count():
        raise ValueError("Unassigned session")
    check_overlap(out)
    return out


def fit_rows(frame, branch):
    """Use only within a full training or calibration partition."""
    if frame["fold"].n_unique() != 1 or frame["fold"][0] not in (0, 1):
        raise ValueError("Expected training or calibration only")
    if branch == "binary":
        return frame
    if branch == "family":
        return frame.filter(pl.col("binary") == "ATTACK")
    if branch == "anomaly":
        return frame.filter((pl.col("binary") == "BENIGN").all().over("group"))
    raise ValueError("Unknown branch")


def verify(folder, source, assigned, write=False):
    report = {
        "seed": SEED,
        "group_percent": list(RATIOS),
        "strata": ["day", "original attack label", "mixed"],
        "input_sha256": digest(source),
        "archive_sha256": (source.parent / "source.sha256").read_text().strip(),
        "partitions": {},
    }
    for i, name in enumerate(NAMES):
        rows = assigned.filter(pl.col("fold") == i)
        file = folder / f"{name}.parquet"
        if write:
            (
                pl.scan_parquet(source)
                .with_row_index("_idx")
                .filter(pl.Series(assigned["fold"] == i))
                .drop("_idx", "temporal", "grouped")
                .with_columns(pl.lit(i, dtype=pl.UInt8).alias("fold"))
                .sink_parquet(file)
            )
        saved = pl.read_parquet(file, columns=KEYS + ["fold"])
        if not saved.equals(rows.select(KEYS + ["fold"])):
            raise ValueError(f"Membership mismatch in {name}")
        pure = rows.filter((pl.col("binary") == "BENIGN").all().over("group")).height
        n = (
            rows.height,
            rows["group"].n_unique(),
            int((rows["binary"] == "ATTACK").sum()),
            pure,
        )
        if (
            n != EXPECTED[i]
            or rows["label"].n_unique() != COVERAGE[0]
            or rows["family"].drop_nulls().n_unique() != COVERAGE[1]
        ):
            raise ValueError(f"Unexpected preview inventory for {name}: {n}")
        info = {
            "rows": n[0],
            "sessions": n[1],
            "attacks": n[2],
            "pure_benign": pure,
            "sha256": digest(file),
            "labels": rows.group_by("label")
            .agg(pl.len(), pl.col("group").n_unique())
            .sort("label")
            .to_dicts(),
        }
        if i < 2:
            info["eligible"] = {
                k: fit_rows(rows, k).height for k in ("binary", "family", "anomaly")
            }
        report["partitions"][name] = info
    path = folder / "manifest.json"
    if write:
        path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    elif json.loads(path.read_text()) != report:
        raise ValueError("Frozen manifest or data changed")
    return report


def freeze(root=ROOT):
    source = root / "flows.parquet"
    folder = root / "split_v1"
    assigned = assign(pl.read_parquet(source, columns=KEYS))
    if folder.exists():
        return verify(folder, source, assigned)
    with TemporaryDirectory(dir=root) as tmp:
        stage = Path(tmp) / "split_v1"
        stage.mkdir()
        report = verify(stage, source, assigned, write=True)
        stage.rename(folder)
    return report


if __name__ == "__main__":
    for name, stats in freeze()["partitions"].items():
        print(
            name,
            stats["rows"],
            stats["sessions"],
            stats.get("eligible", "common evaluation"),
        )
