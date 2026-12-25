"""Local resource benchmark and validation parity. No test access."""

import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter, process_time
from zipfile import ZipFile

import numpy as np
import polars as pl
from sklearn.calibration import calibration_curve
from sklearn.metrics import precision_recall_curve, roc_curve

from vigil import bundle, fusion
from vigil.partition import digest
from vigil.phase_features import DIR, SPLIT
from vigil.pipeline import COLUMNS, VigilPipeline, engineer, read_csv
from vigil.selection import clean


def run(path):
    report = {}

    def timed(key, fn):
        t = perf_counter()
        result = fn()
        report[key] = round((perf_counter() - t) * 1000, 3)
        return result

    cpu = process_time()
    t = perf_counter()
    model = timed("load", VigilPipeline.load)
    raw = timed("parse", lambda: read_csv(path))
    x = timed("features", lambda: engineer(raw))
    out = timed("inference", lambda: model.analyze(x))
    report["cold_ms"] = (perf_counter() - t) * 1000
    report["cpu_cores"] = (process_time() - cpu) / (perf_counter() - t)
    report["peak_mib"] = (
        int(Path("/proc/self/status").read_text().split("VmHWM:")[1].split()[0]) / 1024
    )
    report["rows"] = x.height
    report["warm_ms"] = {}
    for n in (1, 100, 1000, 10000, 100000, x.height):
        samples = []
        for _ in range(10 if n <= 10000 else 3):
            start = perf_counter()
            model.analyze(x.head(n))
            samples.append((perf_counter() - start) * 1000)
        report["warm_ms"][n] = np.percentile(samples, [50, 95, 99]).tolist()
        print(n, report["warm_ms"][n], flush=True)
    from contextlib import ExitStack
    from unittest.mock import patch

    from vigil import anomaly, binary, family

    def profile(fn, key):
        report[key] = 0

        def wrapped(*args, **kwargs):
            start = perf_counter()
            result = fn(*args, **kwargs)
            report[key] += (perf_counter() - start) * 1000
            return result

        return wrapped

    with ExitStack() as stack:
        for module, key in [
            (binary, "predict"),
            (family, "predict"),
            (anomaly, "predict"),
            (fusion, "decide"),
        ]:
            stack.enter_context(
                patch.object(
                    module, key, profile(getattr(module, key), module.__name__)
                )
            )
        again = model.analyze(x, 32768)
        assert again["decision"].equals(out["decision"])
    reference = pl.read_parquet(DIR / "validation.parquet")
    for m in [model.b, model.f, model.a]:
        cols = m["features"]
        np.testing.assert_allclose(
            clean(x.select(cols).to_numpy()),
            clean(reference.select(cols).to_numpy()),
            rtol=0,
            atol=0,
        )
    data = fusion.inputs()
    p, g, l, c, s, h, y, _ = data
    a, r = fusion.decide(*data[:6], model.rules)
    for name, expected in [("binary_positive", g), ("anomaly_flag", h), ("family", l)]:
        np.testing.assert_array_equal(
            out[name].fill_null("" if name == "family" else False).to_numpy(), expected
        )
    np.testing.assert_array_equal(
        out["decision"].to_numpy(),
        np.select([a, r], ["ATTACK_ALERT", "ANOMALY_REVIEW"], default="UNFLAGGED"),
    )
    for name, expected in [
        ("binary_probability", p),
        ("anomaly_score", s),
        ("confidence", c),
    ]:
        np.testing.assert_allclose(
            out[name].fill_null(0).to_numpy(), expected, atol=1e-6
        )
    report["parity"] = True
    for key, (u, v, *_) in [
        ("roc", roc_curve(y, p)),
        ("pr", precision_recall_curve(y, p)),
        ("calibration", calibration_curve(y, p, n_bins=10, strategy="uniform")),
    ]:
        idx = np.unique(np.linspace(0, len(u) - 1, min(300, len(u))).astype(int))
        report[key] = [u[idx].tolist(), v[idx].tolist()]
    z = clean(x.select(model.a["features"]).to_numpy())
    z = model.a["scaler"].transform(
        np.log1p(np.where(np.isnan(z), model.a["medians"], z))
    )
    m = model.a["model"]
    residual = (z - m.inverse_transform(m.transform(z))) ** 2
    report["residual"] = dict(
        zip(model.a["features"], residual[h].mean(axis=0).tolist(), strict=True)
    )
    report["importance"] = dict(
        zip(
            model.f["features"],
            model.f["model"].feature_importances_.tolist(),
            strict=True,
        )
    )
    report["score_quantiles"] = {
        k: np.percentile(s[mask], [10, 25, 50, 75, 90, 99]).tolist()
        for k, mask in [("benign", ~y), ("attack", y)]
    }
    (bundle.DOC / "benchmark.json").write_text(json.dumps(report, indent=2) + "\n")


def export_validation(path):
    archive = Path(
        os.environ.get(
            "VIGIL_CSV_ZIP", Path.home() / "Downloads/GeneratedLabelledFlows.zip"
        )
    )
    assert (
        digest(archive)
        == json.loads((SPLIT / "manifest.json").read_text())["archive_sha256"]
    )
    ids = pl.read_parquet(
        SPLIT / "validation.parquet", columns=["source", "record"]
    ).with_row_index()
    pieces = []
    with ZipFile(archive) as z:
        for member in z.namelist():
            if not member.endswith(".csv"):
                continue
            raw = z.read(member)
            header = [v.strip() for v in raw.split(b"\n", 1)[0].decode().split(",")]
            f = pl.read_csv(
                raw,
                has_header=False,
                skip_rows=1,
                infer_schema=False,
                encoding="utf8-lossy",
                columns=sorted(header.index(v) for v in COLUMNS.values()),
            )
            f.columns = [v for v in header if v in COLUMNS.values()]
            pieces.append(
                ids.filter(pl.col("source") == Path(member).name).join(
                    f.with_row_index("record", offset=2), on="record"
                )
            )
    d = pl.concat(pieces).sort("index").select(list(COLUMNS.values()))
    assert d.height == 425311
    d.write_csv(path)
    print(d.shape)


if __name__ == "__main__":
    with TemporaryDirectory(dir=DIR.parent) as tmp:
        path = Path(tmp) / "validation.csv"
        export_validation(path)
        import subprocess
        import sys

        subprocess.run(
            [
                sys.executable,
                "-c",
                "import sys; from vigil.benchmark import run; run(sys.argv[1])",
                str(path),
            ],
            check=True,
        )
