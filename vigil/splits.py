"""Local CICIDS-2017 extraction and group-preserving experimental partitions."""

from datetime import datetime
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import polars as pl

SEED = 42
TIMEOUT = 120
FIELDS = {
    "duration_s": "Flow Duration",
    "fwd_packets": "Total Fwd Packets",
    "bwd_packets": "Total Backward Packets",
    "fwd_bytes": "Total Length of Fwd Packets",
    "bwd_bytes": "Total Length of Bwd Packets",
    "fwd_max": "Fwd Packet Length Max",
    "bwd_max": "Bwd Packet Length Max",
    "fwd_mean": "Fwd Packet Length Mean",
    "bwd_mean": "Bwd Packet Length Mean",
    "fwd_std": "Fwd Packet Length Std",
    "bwd_std": "Bwd Packet Length Std",
    "iat_mean": "Flow IAT Mean",
    "iat_std": "Flow IAT Std",
    "iat_max": "Flow IAT Max",
    "syn": "SYN Flag Count",
    "ack": "ACK Flag Count",
    "fin": "FIN Flag Count",
    "psh": "PSH Flag Count",
}
EXTRA = {
    "fwd_min": "Fwd Packet Length Min",
    "bwd_min": "Bwd Packet Length Min",
    "length_mean": "Packet Length Mean",
    "length_std": "Packet Length Std",
    "fwd_iat": "Fwd IAT Mean",
    "bwd_iat": "Bwd IAT Mean",
    "active_mean": "Active Mean",
    "idle_mean": "Idle Mean",
    "fwd_iat_std": "Fwd IAT Std",
    "bwd_iat_std": "Bwd IAT Std",
    "rst": "RST Flag Count",
    "urg": "URG Flag Count",
}
FLAGS = {"syn", "ack", "fin", "psh", "rst", "urg"}


@lru_cache(maxsize=100000)
def timestamp(s):
    fmt = "%d/%m/%Y %H:%M" + (":%S" if s.count(":") == 2 else "")
    dt = datetime.strptime(s, fmt)
    if (dt.year, dt.month) != (2017, 7) or not 3 <= dt.day <= 7:
        raise ValueError("Unexpected capture date")
    hour = dt.hour + (12 if 1 <= dt.hour <= 5 else 0)
    return dt.day * 86400 + hour * 3600 + dt.minute * 60 + dt.second


def session_ids(key, start, duration, timeout=TIMEOUT):
    """Start and duration are integer microseconds. Restore original row order."""
    order = np.lexsort((duration, start, key))
    k, t, d = key[order], start[order], duration[order]
    first = np.r_[True, k[1:] != k[:-1]]
    # Disjoint numeric ranges let maximum.accumulate reset at each key.
    span = int((t + d).max() - t.min()) + 1
    if span * int(first.sum()) + int(t.max()) >= 2**63:
        raise OverflowError("Session ranges exceed int64")
    offset = np.cumsum(first, dtype=np.int64) * span
    ends = np.maximum.accumulate(t + d + offset)
    first[1:] |= (t[1:] + offset[1:] - ends[:-1]) > timeout * 1_000_000
    groups = np.empty(len(k), dtype=np.int32)
    groups[order] = first.cumsum() - 1
    return groups


def read_flows(path):
    parts = []
    fields = FIELDS | EXTRA
    with ZipFile(path) as z:
        for name in sorted(z.namelist()):
            if not name.endswith(".csv"):
                continue
            raw = z.read(name)
            if "WebAttacks" in name:
                raw = raw.decode("cp1252").encode()
            header = [v.strip() for v in raw[:4096].splitlines()[0].decode().split(",")]
            assert len(header) == 85 and all(
                header.count(v) == 1 for v in fields.values()
            )
            frame = pl.read_csv(
                raw, has_header=False, skip_rows=1, infer_schema=False, low_memory=True
            )
            del raw
            frame.columns = [f"c{i}" for i in range(len(header))]
            # Full-record fingerprint for an independent duplicate check.
            signature = frame.hash_rows(seed=42)

            def col(field, header=header):
                return pl.col(f"c{header.index(field)}").str.strip_chars()

            a = pl.concat_str(col("Source IP"), col("Source Port"), separator=":")
            b = pl.concat_str(
                col("Destination IP"), col("Destination Port"), separator=":"
            )
            key = pl.struct(
                pl.min_horizontal(a, b).alias("a"),
                pl.max_horizontal(a, b).alias("b"),
                col("Protocol"),
            ).hash(seed=42)
            df = frame.select(
                pl.lit(Path(name).name).alias("source"),
                pl.int_range(2, pl.len() + 2).alias("record"),
                signature.alias("fingerprint"),
                key.alias("key"),
                col("Label").alias("label"),
                col("Timestamp").alias("time"),
                *[
                    col(v).cast(pl.Float64, strict=False).alias(k)
                    for k, v in fields.items()
                ],
            )
            del frame
            d, f, b = (pl.col(k) for k in ("duration_s", "fwd_packets", "bwd_packets"))
            df = df.filter(
                d.is_finite()
                & (d >= 0)
                & f.is_finite()
                & b.is_finite()
                & (f >= 0)
                & (b >= 0)
                & (f == f.floor())
                & (b == b.floor())
                & (f + b > 0)
            )
            parts.append(
                df.with_columns(
                    pl.col("time")
                    .map_elements(timestamp, return_dtype=pl.Int64)
                    .alias("start"),
                    (d / 1_000_000).alias("duration_s"),
                ).drop("time")
            )
    df = pl.concat(parts)
    assert df.height == 2_830_628 and df["key"].n_unique() == 1_085_040
    groups = session_ids(
        df["key"].to_numpy(),
        df["start"].to_numpy() * 1_000_000,
        np.rint(df["duration_s"].to_numpy() * 1e6).astype(np.int64),
    )
    assert groups.max() + 1 == 1_832_307
    return df.with_columns(
        pl.Series("group", groups), (pl.col("start") // 86400).alias("day")
    )


def assign(df):
    g = df["group"].to_numpy()
    day = df["day"].to_numpy()
    attack = (df["label"] != "BENIGN").to_numpy()
    _, y = np.unique(df["label"].to_numpy(), return_inverse=True)
    size = int(g.max()) + 1
    strata = np.zeros(size, dtype=int)
    np.maximum.at(strata, g, np.where(attack, y + 1, 0))
    normal = strata[g] == 0
    # 0 train, 1 calibration, 2 validation, 3 test, 4 supplement, 5 locked out
    temporal = np.select(
        [day == 3, (day == 4) & normal, day == 4, day == 7], [0, 1, 4, 3], default=2
    )
    # Friday and Tuesday attack groups stay outside the comparison.
    rng = np.random.default_rng(SEED)
    grouped = np.full(size, 5)
    grouped[g[day == 3]] = 0
    grouped[g[(day == 4) & normal]] = 1
    active = np.unique(g[(day == 5) | (day == 6)])
    for label in np.unique(strata[active]):
        ids = rng.permutation(active[strata[active] == label])
        if label == 0:
            train, cal, valid, test = np.split(
                ids, [len(ids) // 4, len(ids) // 2, 3 * len(ids) // 4]
            )
            grouped[train], grouped[cal] = 0, 1
        else:
            valid, test = np.split(ids, [len(ids) // 2])
        grouped[valid], grouped[test] = 2, 3
    grouped = grouped[g]
    for split in [temporal, grouped]:
        check_split(g, df["fingerprint"].to_numpy(), split, attack, day)
    return df.with_columns(
        pl.Series("temporal", temporal), pl.Series("grouped", grouped)
    )


def check_split(groups, fingerprints, split, attack, day):
    assert not np.any(attack & (split < 2))
    assert np.all(split[day == 3] == 0)
    for key in (groups, fingerprints):
        order = np.argsort(key)
        assert not np.any((np.diff(key[order]) == 0) & (np.diff(split[order]) != 0))


def prepare(path, folder):
    folder.mkdir(parents=True, exist_ok=True)
    digest = sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(2**20), b""):
            digest.update(chunk)
    df = assign(read_flows(path))
    df.write_parquet(folder / "flows.parquet")
    (folder / "source.sha256").write_text(digest.hexdigest())
    return df
