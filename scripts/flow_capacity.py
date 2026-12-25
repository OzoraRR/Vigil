"""Temporary local All Flows sizing study. Launch with python -m scripts.flow_capacity."""

import subprocess
import sys
import tempfile
from pathlib import Path
from time import perf_counter

import polars as pl


def query(path, mode):
    def memory(key):
        return (
            int(Path("/proc/self/status").read_text().split(key + ":")[1].split()[0])
            / 1024
        )

    start = memory("VmRSS")
    q = pl.scan_parquet(path).select(
        "flow_id", "time", "src", "dst", "sport", "port", "proto", "decision", "family"
    )
    t = perf_counter()
    if mode == "filter":
        q = q.filter(pl.col("decision") == "UNFLAGGED").sort("time", descending=True)
    page = q.head(100).collect()
    elapsed = perf_counter() - t
    print(
        mode,
        len(page),
        len(page.write_json().encode()),
        elapsed,
        start,
        memory("VmHWM"),
    )


def measure():
    from vigil.benchmark import export_validation
    from vigil.pipeline import VigilPipeline, engineer, read_csv

    with tempfile.TemporaryDirectory(dir="data/phase1") as tmp:
        d = Path(tmp)
        export_validation(d / "v.csv")
        raw = read_csv(d / "v.csv")
        x = engineer(raw)
        results = VigilPipeline.load().analyze(x)
        base = raw.select("time", "src", "dst", "sport", "port", "proto").hstack(
            results
        )
        for name, df in [
            ("index", base),
            ("detail", base.hstack(x)),
            ("unflagged", base.filter(pl.col("decision") == "UNFLAGGED")),
        ]:
            file = d / (name + ".parquet")
            df.write_parquet(file, row_group_size=16384)
            print(name, len(df), file.stat().st_size, df.estimated_size(), flush=True)
        for mode in ("page", "filter"):
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "scripts.flow_capacity",
                    str(d / "index.parquet"),
                    mode,
                ],
                check=True,
            )


if __name__ == "__main__":
    if len(sys.argv) == 1:
        measure()
    else:
        query(*sys.argv[1:])
