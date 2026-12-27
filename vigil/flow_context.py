"""Build a closed flow's allowlisted evidence from one ML import."""

from typing import Literal

import polars as pl
from pydantic import Field, model_validator

from vigil.advice import Detector, Evidence, Packets, Window
from vigil.bundle import manifest
from vigil.fusion import apply_rule
from vigil.label_audit import FAMILIES

# Reproduce with python -m scripts.packet_reference. No runtime training-data access.
REFERENCE = {
    "version": "1.0.0",
    "split": "d22eb3106b759b4769c8ff8fa976408c4a1bb804da6603d231caad66900779b2",
    "rows": 1338835,
    "median": 4.0,
    "p95": 41.0,
}
INPUTS = [
    "version",
    "clock",
    "src",
    "dst",
    "port",
    "proto",
    "total_packets",
    "decision",
    "binary_probability",
    "binary_threshold",
    "binary_positive",
    "family",
    "confidence",
    "anomaly_score",
    "anomaly_threshold",
    "anomaly_flag",
    "reason",
]


class Prediction(Detector):
    queue: Literal["ATTACK_ALERT", "ANOMALY_REVIEW", "UNFLAGGED"]
    version: Literal["1.0.0"]
    probability: float = Field(ge=0, le=1)
    binary_threshold: float = Field(ge=0, le=1)
    family: str | None
    confidence: float | None = Field(ge=0, le=1)
    reason: Literal[
        "BOTH_POSITIVE", "PCA_ONLY", "FUSION_ACCEPTED", "FUSION_SUPPRESSED", "NEITHER"
    ]

    @model_validator(mode="after")
    def routing(self):
        gate = self.probability >= self.binary_threshold
        pca = self.pca_error > self.threshold
        if gate:
            if self.family not in FAMILIES or self.confidence is None:
                raise ValueError("Missing family result")
            expected = (
                ("ATTACK_ALERT", "BOTH_POSITIVE")
                if pca
                else (
                    ("ATTACK_ALERT", "FUSION_ACCEPTED")
                    if self.queue == "ATTACK_ALERT"
                    else ("UNFLAGGED", "FUSION_SUPPRESSED")
                )
            )
        else:
            if self.family is not None or self.confidence is not None:
                raise ValueError("Unexpected family")
            expected = (
                ("ANOMALY_REVIEW", "PCA_ONLY") if pca else ("UNFLAGGED", "NEITHER")
            )
        if (self.queue, self.reason) != expected:
            raise ValueError("Inconsistent routing")
        return self


class FlowEvidence(Evidence):
    detector: Prediction
    benign_median: float = Field(ge=0)

    def facts(self):
        d = self.detector
        family = (
            f", predicted family={d.family}, confidence={d.confidence}"
            if d.family
            else ""
        )
        return (
            super().facts()
            + f"\nTraining median={self.benign_median:g} packets. ML {d.version}: binary P(attack)={d.probability}, threshold={d.binary_threshold}, fusion={d.reason}{family}. Predictions are not labels. Coverage reflects observed capture bounds only."
        )


def context(frame: pl.LazyFrame, row: dict):
    """Count preceding starts, excluding ties and varying source ports."""
    t = row["clock"]
    clock = pl.col("clock")
    start = (
        frame.filter((clock >= t // 86400 * 86400) & (clock <= t))
        .select(clock.min())
        .collect()
        .item()
    )
    src = pl.col("src") == row["src"]
    dst = pl.col("dst") == row["dst"]
    exact = (
        src & dst & (pl.col("port") == row["port"]) & (pl.col("proto") == row["proto"])
    )
    groups = {"src": src, "dst": dst, "exact": exact, "unique": src | dst}
    widths = (60, 300, 900)
    counts = (
        frame.filter((clock >= t - 900) & (clock < t))
        .select(
            [
                ((clock >= t - w) & expr).sum().alias(f"{key}{w}")
                for w in widths
                for key, expr in groups.items()
            ]
        )
        .collect()
        .row(0, named=True)
    )
    return {
        f"w{w}": Window(partial=t - start < w, **{k: counts[f"{k}{w}"] for k in groups})
        for w in widths
    }


def build(frame: pl.LazyFrame, row: dict, model):
    spec = manifest()
    if (
        any(row["version"] != v for v in (REFERENCE["version"], spec["version"]))
        or REFERENCE["split"] != spec["split"]
    ):
        raise ValueError("Reference mismatch")
    n = row["total_packets"]
    if not 0 < n < 2**24 or int(n) != n:
        raise ValueError("Unrepresentable stored packet count")
    d = Prediction(
        queue=row["decision"],
        version=row["version"],
        probability=row["binary_probability"],
        binary_threshold=row["binary_threshold"],
        family=row["family"],
        confidence=row["confidence"],
        pca_error=row["anomaly_score"],
        threshold=row["anomaly_threshold"],
        reason=row["reason"],
    )
    if row["binary_positive"] != (d.probability >= d.binary_threshold) or row[
        "anomaly_flag"
    ] != (d.pca_error > d.threshold):
        raise ValueError("Flag mismatch")
    if (
        d.binary_threshold != model.b["threshold"]
        or d.threshold != model.a["threshold"]
    ):
        raise ValueError("Unexpected threshold")
    if d.family is not None:
        accepted = apply_rule(
            d.probability,
            d.confidence,
            d.pca_error,
            row["anomaly_flag"],
            model.rules[d.family],
        )
        if accepted != (d.queue == "ATTACK_ALERT"):
            raise ValueError("Fusion policy mismatch")
    return FlowEvidence(
        **context(frame, row),
        detector=d,
        packets=Packets(observed=int(n), benign_p95=REFERENCE["p95"]),
        benign_median=REFERENCE["median"],
    )
