"""Offline CICIDS-2017 inference without labels."""

import csv
from io import BytesIO
from pathlib import Path

import numpy as np
import polars as pl

from vigil import anomaly, binary, bundle, family, fusion
from vigil.experiment import features
from vigil.phase_features import endpoint_features, history
from vigil.selection import clean
from vigil.splits import EXTRA, FIELDS, timestamp

COLUMNS = (
    FIELDS
    | EXTRA
    | {
        "src": "Source IP",
        "dst": "Destination IP",
        "sport": "Source Port",
        "port": "Destination Port",
        "proto": "Protocol",
        "time": "Timestamp",
    }
)


def csv_header(path):
    with BytesIO(path) if isinstance(path, bytes) else Path(path).open("rb") as stream:
        first = stream.readline().decode("utf-8-sig", errors="replace")
    return [s.strip() for s in next(csv.reader([first]), [])]


def read_csv(path, unit="us"):
    if unit != "us":
        raise ValueError("CIC flow duration must be in microseconds")
    header = csv_header(path)
    bad = [v for v in COLUMNS.values() if header.count(v) != 1]
    if bad:
        raise ValueError("Missing or ambiguous CIC columns: " + ", ".join(bad))
    frame = pl.read_csv(
        path,
        has_header=False,
        skip_rows=1,
        infer_schema=False,
        encoding="utf8-lossy",
        columns=sorted(header.index(v) for v in COLUMNS.values()),
    )
    inverse = {v: k for k, v in COLUMNS.items()}
    frame.columns = [inverse[v] for v in header if v in inverse]
    return frame.select(list(COLUMNS)).with_columns(pl.all().str.strip_chars())


def engineer(frame):
    if not frame.height:
        raise ValueError("Empty input")
    d = frame.with_columns(
        pl.col(list(FIELDS | EXTRA)).cast(pl.Float64, strict=False),
        pl.col("sport", "port").cast(pl.UInt16),
        pl.col("proto").cast(pl.UInt8),
    )
    dur, f, b = (pl.col(k) for k in ("duration_s", "fwd_packets", "bwd_packets"))
    ok = (
        dur.is_finite()
        & (dur >= 0)
        & f.is_finite()
        & b.is_finite()
        & (f >= 0)
        & (b >= 0)
        & (f == f.floor())
        & (b == b.floor())
        & (f + b > 0)
    )
    if not d.select(ok.fill_null(False).all()).item() or sum(
        d.select("time", "src", "dst", "sport", "port", "proto").null_count().row(0)
    ):
        raise ValueError("Invalid duration, packet count or endpoint metadata")
    d = d.with_columns(
        (dur / 1e6).alias("duration_s"),
        pl.col("time").map_elements(timestamp, return_dtype=pl.Int64).alias("start"),
        pl.lit(0).alias("fold"),
    )
    events = d.with_columns(
        (pl.col("start") // 86400).alias("day"), pl.col("src", "dst").hash(seed=42)
    )
    return (
        features(d)
        .cast(pl.Float32)
        .hstack(endpoint_features(d))
        .hstack(history(events))
    )


class VigilPipeline:
    @classmethod
    def load(cls, folder=bundle.DEFAULT):
        obj = cls()
        obj.b, obj.f, obj.a, obj.rules = bundle.load(folder)
        return obj

    def analyze_csv(self, path, batch_size=65536, unit="us"):
        return self.analyze(engineer(read_csv(path, unit)), batch_size)

    def analyze(self, x, batch_size=65536):
        if batch_size < 1 or not x.height:
            raise ValueError("Expected rows and positive batch size")
        return pl.concat(
            [self.predict(block) for block in x.iter_slices(batch_size)]
        ).with_row_index("flow_id", offset=1)

    def predict(self, x):
        p, g = binary.predict(self.b, clean(x.select(self.b["features"]).to_numpy()))
        label = np.full(len(g), "", dtype=object)
        conf = np.zeros(len(g))
        if g.any():
            probs = family.predict(self.f, x.select(self.f["features"]).to_numpy()[g])
            label[g] = self.f["model"].classes_[probs.argmax(1)]
            conf[g] = probs.max(1)
        s, h = anomaly.predict(self.a, x.select(self.a["features"]).to_numpy())
        attack, review = fusion.decide(p, g, label, conf, s, h, self.rules)
        floors = np.full((len(g), 4), np.nan)
        for k, rule in self.rules.items():
            floors[label == k] = rule
        return pl.DataFrame(
            {
                **{
                    key: pl.Series(floors[:, i], nan_to_null=True)
                    for i, key in enumerate(
                        [
                            "binary_floor",
                            "confidence_floor",
                            "support_cutoff",
                            "fallback_floor",
                        ]
                    )
                },
                "binary_positive": g,
                "binary_probability": p,
                "family": label.tolist(),
                "confidence": conf,
                "anomaly_score": s,
                "anomaly_flag": h,
                "decision": np.select(
                    [attack, review],
                    ["ATTACK_ALERT", "ANOMALY_REVIEW"],
                    default="UNFLAGGED",
                ),
                "reason": np.select(
                    [g & h, review, attack, g],
                    [
                        "BOTH_POSITIVE",
                        "PCA_ONLY",
                        "FUSION_ACCEPTED",
                        "FUSION_SUPPRESSED",
                    ],
                    default="NEITHER",
                ),
            }
        ).with_columns(
            pl.when(pl.col("binary_positive")).then(pl.col("family", "confidence")),
            pl.lit(bundle.VERSION).alias("version"),
            pl.lit(self.b["threshold"]).alias("binary_threshold"),
            pl.lit(self.a["threshold"]).alias("anomaly_threshold"),
        )

    def explain(self, x, index):
        """Explain a row of an already engineered frame without revealing endpoints."""
        if not 0 <= index < x.height:
            raise IndexError(index)
        row = x.slice(index, 1)
        return {
            "prediction": self.predict(row).row(0, named=True),
            "pca_contributions": self.pca_contributions(row),
        }

    def pca_contributions(self, row):
        """Decompose reconstruction error without running the classifiers again."""
        if row.height != 1:
            raise ValueError("Expected a single flow")
        model = self.a["model"]
        values = clean(row.select(self.a["features"]).to_numpy())
        z = self.a["scaler"].transform(
            np.log1p(np.where(np.isnan(values), self.a["medians"], values))
        )
        residual = (z - model.inverse_transform(model.transform(z))) ** 2
        return dict(
            zip(
                self.a["features"],
                (residual[0] / values.shape[1]).tolist(),
                strict=True,
            )
        )
