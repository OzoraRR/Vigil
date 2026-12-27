"""Validation-only D42 context study. No model fitting or LLM calls."""

import json
import os
from bisect import bisect_left
from itertools import combinations
from pathlib import Path
from time import perf_counter, process_time

import numpy as np
import polars as pl

WINDOWS = (10, 60, 300, 900, 3600)
BASE = (60, 900)
PROBES = (120, 180, 240, 360, 600, 720, 1200, 1800, 2700)
GROUPS = (["src", "dst", "port", "proto"], ["src"], ["dst"], ["src", "dst"])
ROOT = Path("data/phase1")


def memory(field):
    return (
        float(Path("/proc/self/status").read_text().split(field + ":")[1].split()[0])
        / 1024
    )


def prepare(path):
    from vigil import fusion
    from vigil.partition import digest
    from vigil.phase_features import metadata

    split = ROOT / "split_v1"
    manifest = json.loads((split / "manifest.json").read_text())
    archive = Path(os.environ["VIGIL_CSV_ZIP"])
    file = split / "validation.parquet"
    if (
        digest(archive) != manifest["archive_sha256"]
        or digest(file) != manifest["partitions"]["validation"]["sha256"]
    ):
        raise ValueError("Archive or validation hash mismatch")
    ids = pl.read_parquet(file, columns=["source", "record", "start", "day"])
    events = ids.join(
        metadata(archive),
        on=["source", "record"],
        how="left",
        validate="1:1",
        maintain_order="left",
    )
    assert not sum(events.null_count().row(0))
    policy = json.loads((fusion.OUT / "policy.json").read_text())
    with np.load(fusion.OUT / "val.npz") as v:
        attack, review = fusion.decide(*(v[k] for k in "pglcsh"), policy["rules"])
    assert (len(ids), attack.sum(), review.sum()) == (425311, 83819, 6245)
    assert events.filter((pl.col("day") != 3) & (pl.col("start") % 60 != 0)).is_empty()
    events.select("start", "day", "src", "dst", "port", "proto").with_columns(
        queue=pl.Series(attack | review), review=pl.Series(review)
    ).write_parquet(path)


def build(frame):
    # disjoint ranges prevent the lookback from spilling into another key
    times = frame["start"].to_numpy()
    stride = int(np.ptp(times)) + max(WINDOWS) + 1
    result = []
    for cols in GROUPS:
        key = (
            frame.select(pl.struct(cols).rank("dense").cast(pl.Int64))
            .to_series()
            .to_numpy()
        )
        clock = key * stride + times
        result.append((clock, np.sort(clock)))
    return result


def counts(index, seconds):
    values = []
    for clock, ordered in index:
        values.append(
            np.searchsorted(ordered, clock) - np.searchsorted(ordered, clock - seconds)
        )
    exact, src, dst, pair = values
    return np.column_stack((exact, src, dst, src + dst - pair)).astype(np.int32)


def query(index, i, windows, seconds, history):
    keys = []
    for clock, ordered in index:
        t = int(clock[i])
        keys.append((ordered, t, bisect_left(ordered, t)))
    result = {}
    for w in windows:
        if w == 10 and not seconds:
            result[w] = None
            continue
        a, b, c, d = (end - bisect_left(arr, t - w) for arr, t, end in keys)
        result[w] = {
            "exact": a,
            "src": b,
            "dst": c,
            "unique": b + c - d,
            "partial": bool(history < w),
        }
    return json.dumps(result, separators=(",", ":"))


def benchmark(index, sample, windows, seconds, history):
    sizes = []
    delays = []
    for i in sample[:50]:
        query(index, i, windows, seconds[i], history[i])
    cpu = process_time()
    for i in sample:
        start = perf_counter()
        msg = query(index, i, windows, seconds[i], history[i])
        delays.append((perf_counter() - start) * 1e6)
        sizes.append(len(msg.encode()))
    cpu = (process_time() - cpu) * 1e6 / len(sample)
    return {
        "cpu_us": round(cpu, 2),
        "p50_us": round(float(np.median(delays)), 2),
        "p95_us": round(float(np.percentile(delays, 95)), 2),
        "mean_bytes": round(float(np.mean(sizes)), 1),
        "p95_bytes": int(np.percentile(sizes, 95)),
    }


def study(path):
    frame = pl.read_parquet(path)
    q = frame["queue"].to_numpy()
    seconds = (frame["day"] == 3).to_numpy()
    history = (
        frame.select(pl.col("start") - pl.col("start").min().over("day"))
        .to_series()
        .to_numpy()
    )
    report = {
        "rows": len(frame),
        "queued": int(q.sum()),
        "second_precision": int(seconds.sum()),
        "queued_seconds": int((q & seconds).sum()),
    }
    before = memory("VmRSS")
    start = perf_counter()
    cpu = process_time()
    index = build(frame)
    report.update(
        build_s=round(perf_counter() - start, 3),
        build_cpu_s=round(process_time() - cpu, 3),
        index_mib=sum(a.nbytes + b.nbytes for a, b in index) / 2**20,
        rss_before_mib=before,
        rss_after_mib=memory("VmRSS"),
        peak_build_mib=memory("VmHWM"),
    )
    choices = [w for n in range(1, 6) for w in combinations(WINDOWS, n)]
    rng = np.random.default_rng(42)
    samples = [rng.choice(np.flatnonzero(q), 1000, replace=False) for _ in range(3)]
    timings = {w: [] for w in choices}
    for sample in samples:
        for j in rng.permutation(len(choices)):
            w = choices[j]
            timings[w].append(benchmark(index, sample, w, seconds, history))
    report["peak_query_mib"] = memory("VmHWM")
    # Same eligible rows for every proxy comparison, no interpolation across gaps at day start.
    eligible = history >= 3600
    report["eligible"] = int(eligible.sum())
    report["eligible_queue"] = int((eligible & q).sum())
    review = frame["review"].to_numpy()
    cohorts = {
        "all": eligible,
        "queue": eligible & q,
        "alerts": eligible & q & ~review,
        "reviews": eligible & review,
    }
    report["cohorts"] = {name: int(mask.sum()) for name, mask in cohorts.items()}
    actual = {w: counts(index, w) for w in WINDOWS + PROBES}
    # Independent scalar and vector paths must agree, including the union.
    for i in samples[0]:
        result = json.loads(query(index, i, WINDOWS, seconds[i], history[i]))
        for w in WINDOWS:
            row = result[str(w)]
            if row is not None:
                assert [row[k] for k in ("exact", "src", "dst", "unique")] == actual[w][
                    i
                ].tolist()
    # Compare 30-second counts with and without a 10-second measurement on Monday only.
    sub = seconds & (history >= 60)
    truth = counts(index, 30)[sub, :3]
    report["monday_30s"] = {}
    for name, pred in [
        ("60", actual[60][sub, :3] * 0.5),
        ("10_60", 0.6 * actual[10][sub, :3] + 0.4 * actual[60][sub, :3]),
    ]:
        err = np.abs(np.log1p(pred) - np.log1p(truth)).mean(axis=1)
        report["monday_30s"][name] = {
            "all": float(err.mean()),
            "queue": float(err[q[sub]].mean()),
            "queued_rows": int(q[sub].sum()),
        }
    report["coverage"] = {}
    for w in WINDOWS:
        valid = (history >= w) & (seconds if w == 10 else True)
        entry = {}
        for name, mask in [("all", valid), ("queue", valid & q)]:
            m = actual[w][mask]
            entry[name] = {
                "n": len(m),
                "nonzero_pct": np.round(100 * (m > 0).mean(axis=0), 3).tolist()
                if len(m)
                else None,
            }
        report["coverage"][w] = entry
    # Cache segment errors. Last count is carried forward beyond the largest supplied window.
    cache = {}

    def error(left, right, t):
        key = (left, right, t)
        if key not in cache:
            low = actual[left][:, :3] if left else 0
            pred = (
                low
                if right is None
                else low + (actual[right][:, :3] - low) * ((t - left) / (right - left))
            )
            err = np.abs(np.log1p(pred) - np.log1p(actual[t][:, :3])).mean(axis=1)
            cache[key] = [float(err[mask].mean()) for mask in cohorts.values()]
        return cache[key]

    rows = []
    for windows in choices:
        # 10 s is assessed separately, never impute it for minute records.
        usable = [w for w in windows if w >= 60]
        row = {
            "seconds": windows,
            **{
                k: round(float(np.median([run[k] for run in timings[windows]])), 2)
                for k in timings[windows][0]
            },
        }
        if usable:
            values = []
            for t in PROBES:
                left = max([0] + [w for w in usable if w < t])
                right = next((w for w in usable if w > t), None)
                values.append(error(left, right, t))
            for j, name in enumerate(cohorts):
                row[name + "_short"] = round(float(np.mean(values[:6], axis=0)[j]), 5)
                row[name + "_full"] = round(float(np.mean(values, axis=0)[j]), 5)
        rows.append(row)
    report["baseline_seconds"] = BASE
    report["runs"] = rows
    report["study_peak_mib"] = memory("VmHWM")
    return report


if __name__ == "__main__":
    import subprocess
    import sys
    from tempfile import TemporaryDirectory

    with TemporaryDirectory(dir=ROOT) as folder:
        path = Path(folder) / "events.parquet"
        subprocess.run(
            [
                sys.executable,
                "-c",
                "from scripts.context_windows import prepare,Path; import sys; prepare(Path(sys.argv[1]))",
                str(path),
            ],
            check=True,
        )
        report = study(path)
        Path("docs/context_windows.json").write_text(
            json.dumps(report, indent=2) + "\n"
        )
