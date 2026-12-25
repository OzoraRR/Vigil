"""Offline temporal-window comparison. No Friday data or deployment changes."""

import json
import os
import resource
import subprocess
import sys
from pathlib import Path
from time import perf_counter, process_time

import joblib
import numpy as np
import polars as pl

from vigil.context import CONTEXT, counts, join_endpoints
from vigil.improve import D, cutoff, development, matrix, metrics, transform
from vigil.review import verify_source
from vigil.scope import eligible, require_scoped

BASE = Path("data/sprint21/r1")
OUT = Path("data/phase1/windows")
MODES = {
    "baseline": [(60, 60)],
    "tumbling": [(w, w) for w in (10, 60, 300)],
    "sliding": [(w, 1) for w in (10, 60, 300)],
    "hopping": [(w, 5) for w in (10, 60, 300)],
    "hybrid": [(10, 1), (60, 5), (300, 5)],
}


def prepare():
    archive = Path(
        os.environ.get(
            "VIGIL_CSV_ZIP", Path.home() / "Downloads/GeneratedLabelledFlows.zip"
        )
    )
    verify_source(archive, Path("data/sprint2"))
    df = (
        pl.scan_parquet("data/sprint2/flows.parquet")
        .filter(eligible() & (pl.col("temporal") < 3))
        .collect()
    )
    development(df)
    b = joblib.load(BASE / "selected.joblib")
    assert (
        b["key"] == "D-hybrid"
        and b["prep"]["names"] == D + CONTEXT
        and b["target"] == 0.005
        and b["burst_weight"] == 0.15
    )
    assert b["source_sha256"] == Path("data/sprint2/source.sha256").read_text().strip()
    events = join_endpoints(df, archive)
    df = df.hstack(
        counts(
            events.with_row_index("seq").with_columns(
                (pl.col("start") // 60).alias("minute")
            ),
            1,
        )
    )
    keys = events.select(
        pl.struct("day", "temporal", "src", "dst").rank("dense").alias("pair"),
        pl.col("port").rank("dense").alias("port"),
    )
    start = perf_counter()
    pieces = []
    for chunk in df.iter_slices(100000):
        z = transform(matrix(chunk, D + CONTEXT), b["prep"])
        pieces.append(-b["model"].score_samples(z[:, : len(D)]))
    print("Shared forest scoring seconds", perf_counter() - start, flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    df.select("start", "label", "temporal", "pair_starts", "pair_ports").hstack(
        keys
    ).with_columns(pl.Series("raw", np.concatenate(pieces))).write_parquet(
        OUT / "events.parquet"
    )


def histories(df, mode):
    # Room between days/pairs exceeds the widest window. All hops divide 90000.
    pair = df["pair"].to_numpy().astype(np.int64)
    time = pair * 90000 + df["start"].to_numpy() % 86400
    port = df["port"].to_numpy()
    order = np.argsort(time, kind="stable")
    t = time[order]
    # An occurrence represents its port until expiry or the next matching start.
    by_port = np.lexsort((t, port[order], pair[order]))
    q = t[by_port]
    same = (np.diff(pair[order][by_port]) == 0) & (np.diff(port[order][by_port]) == 0)
    expiry = np.full(len(t), np.iinfo(np.int64).max)
    expiry[by_port[:-1][same]] = q[1:][same]
    gaps = np.diff(t, prepend=t[0])
    gaps[np.diff(pair[order], prepend=pair[order[0]]) != 0] = 0
    squares = np.r_[0, np.cumsum(gaps * gaps)]
    for width, step in MODES[mode]:
        end = t - t % step
        unique, inverse = np.unique(end, return_inverse=True)
        right = t.searchsorted(unique)
        left = t.searchsorted(unique - width)
        expired = np.sort(np.minimum(t + width, expiry)).searchsorted(unique)
        n = right - left
        ok = n > 1
        mean = np.full(len(n), np.nan)
        std = mean.copy()
        lo, hi = left[ok], right[ok]
        mean[ok] = (t[hi - 1] - t[lo]) / (n[ok] - 1)
        std[ok] = np.sqrt(
            np.maximum(0, (squares[hi] - squares[lo + 1]) / (n[ok] - 1) - mean[ok] ** 2)
        )
        values = np.column_stack((n, right - expired, mean, std)).astype(np.float32)
        result = np.empty((len(t), 4), dtype=np.float32)
        result[order] = values[inverse]
        yield width, result


def run_one(mode):
    start, cpu = perf_counter(), process_time()
    df = pl.read_parquet(OUT / "events.parquet")
    require_scoped(df)
    split = df["temporal"].to_numpy()
    train, cal, val = split == 0, split == 1, split == 2
    assert (train | cal | val).all() and (
        df["label"].to_numpy()[~val] == "BENIGN"
    ).all()
    begin = perf_counter()
    features = dict(histories(df, mode))
    context_s = perf_counter() - begin
    ratio = np.zeros(len(df))
    refs = {}
    for width, values in features.items():
        if mode == "baseline":
            np.testing.assert_array_equal(
                values[:, :2], df.select("pair_starts", "pair_ports").to_numpy()
            )
        ref = np.maximum(1, np.percentile(values[train, :2], 99, axis=0))
        refs[width] = ref.tolist()
        ratio = np.maximum(ratio, (values[:, :2] / ref).max(axis=1))
    scores = df["raw"].to_numpy() + 0.15 * np.log1p(ratio)
    threshold = cutoff(scores[cal], 0.005)
    scores = scores[val]
    labels = df["label"].to_numpy()[val]
    y = labels != "BENIGN"
    pred = scores > threshold
    end = perf_counter()
    used = process_time() - cpu
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024

    def rates(p):
        return {str(k): float(p[labels == k].mean()) for k in np.unique(labels[y])}

    per = rates(pred)
    matched = scores > cutoff(scores[~y], 0.02)
    row = dict(
        mode=mode,
        context_s=context_s,
        total_s=end - start,
        cpu_s=used,
        cpu_pct=100 * used / (end - start),
        peak_mib=peak,
        threshold=threshold,
        refs=refs,
        macro=np.mean(list(per.values())),
        per=per,
        matched=metrics(y, matched),
        **metrics(y, pred),
    )
    print(json.dumps(row))


def benchmark():
    rows = []
    for i in range(3):
        keys = list(MODES)
        for mode in keys[2 * i :] + keys[: 2 * i]:
            r = json.loads(
                subprocess.check_output(
                    [sys.executable, "-m", "vigil.windows", mode],
                    env={
                        **os.environ,
                        "POLARS_MAX_THREADS": "4",
                        "OPENBLAS_NUM_THREADS": "1",
                    },
                )
            )
            rows.append(r)
            print(
                mode,
                *[
                    round(r[k], 5)
                    for k in (
                        "recall",
                        "fpr",
                        "macro",
                        "context_s",
                        "total_s",
                        "cpu_s",
                        "peak_mib",
                    )
                ],
                flush=True,
            )
            (OUT / "results.json").write_text(json.dumps(rows, indent=2))


def precision_check():
    """Repeat the comparison after coarsening Monday to the observed validation clock."""
    df = pl.read_parquet(OUT / "events.parquet")
    require_scoped(df)
    split = df["temporal"].to_numpy()
    train, cal, val = split == 0, split == 1, split == 2
    assert not (df["start"].to_numpy()[~train] % 60).any()
    df = df.with_columns((pl.col("start") // 60 * 60).alias("start"))
    y = df["label"].to_numpy()[val] != "BENIGN"
    scores = {}
    result = {}
    for mode in MODES:
        ratio = np.zeros(len(df))
        for width, values in histories(df, mode):
            if width == 10:
                assert not values[:, :2].any()
            ref = np.maximum(1, np.percentile(values[train, :2], 99, axis=0))
            ratio = np.maximum(ratio, (values[:, :2] / ref).max(axis=1))
        s = df["raw"].to_numpy() + 0.15 * np.log1p(ratio)
        scores[mode] = s
        result[mode] = metrics(y, s[val] > cutoff(s[cal], 0.005))
    for key in ("hopping", "hybrid"):
        np.testing.assert_array_equal(scores[key], scores["sliding"])
    (OUT / "minute_control.json").write_text(json.dumps(result, indent=2))
    return result


if __name__ == "__main__":
    if len(sys.argv) == 1:
        prepare()
        benchmark()
        precision_check()
    else:
        run_one(sys.argv[1])
