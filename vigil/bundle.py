"""Package pinned local models. Never deserialize an unverified payload."""

import hashlib
import io
import json
import platform
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

import joblib
import numpy as np
import polars as pl
import scipy
import sklearn

from vigil.end_to_end import PATHS, REPORT, verify
from vigil.experiment import ENGINEERED
from vigil.partition import digest
from vigil.phase_features import CONTEXT, ENDPOINTS, WINDOWS
from vigil.selected import CONTRACT, selected
from vigil.splits import EXTRA, FIELDS, FLAGS

VERSION = "1.0.0"
DEFAULT = Path("artifacts") / f"vigil-ml-v{VERSION}"
DOC = CONTRACT.parent
FILES = [
    "binary/gate.joblib",
    "family/family.joblib",
    "anomaly/detector.joblib",
    "fusion/policy.json",
    "metadata/feature_sets.json",
]
VERSIONS = {m.__name__: m.__version__ for m in (joblib, np, pl, sklearn, scipy)} | {
    "python": platform.python_version()
}


def registry():
    raw = FIELDS | EXTRA
    formulas = dict(
        zip(
            ENGINEERED,
            [
                "forward + backward packets",
                "forward + backward bytes",
                "forward / total packets",
                "forward / total bytes",
                "total bytes / total packets",
                "total packets / duration_s",
                "total bytes / duration_s",
            ],
            strict=True,
        )
    )
    formulas.update({k: "Indicator for " + k.replace("_", " ") for k in ENDPOINTS})
    context = [
        "starts by source",
        "distinct destinations by source",
        "distinct destination ports by source",
        "starts by destination",
        "distinct sources by destination",
        "starts by ordered pair",
        "distinct destination ports by pair",
        "starts by destination and port",
        "source_hosts / max(source_starts,1)",
        "source_ports / max(source_starts,1)",
    ]
    formulas.update(
        {
            f"{k}_{w}m": f"{v} in prior {w} complete min"
            for w in WINDOWS
            for k, v in zip(CONTEXT, context, strict=True)
        }
    )
    groups = {k: selected(k)[0] for k in ("binary", "family", "anomaly")}
    result = {}
    for k, meaning in (raw | formulas).items():
        unit = {
            "duration_s": "s",
            "pps": "packets/s",
            "bps": "bytes/s",
            "total_bytes": "bytes",
            "avg_bytes": "bytes/packet",
        }.get(k)
        if unit is None:
            if k in ENDPOINTS:
                unit = "indicator"
            elif "ratio" in k or "diversity" in k:
                unit = "ratio"
            elif k in FLAGS or "packets" in k or k not in raw:
                unit = "count"
            elif "iat" in k or k.startswith(("active", "idle")):
                unit = "us"
            else:
                unit = "bytes"
        result[k] = {
            "source": meaning + (" / 1e6" if k == "duration_s" else ""),
            "unit": unit,
            "models": [m for m, cols in groups.items() if k in cols],
        }
    return result


def manifest():
    lock = json.loads((DOC / "evaluation_lock.json").read_text())
    return {
        "version": VERSION,
        "dataset": "CICIDS-2017",
        "split": lock["manifest.json"],
        "dependencies": VERSIONS,
        "files": {k: lock[Path(k).name] for k in FILES},
    }


def load(folder=DEFAULT):
    root = Path(folder)
    spec = manifest()
    if json.loads((root / "manifest.json").read_text()) != spec:
        raise ValueError("Bundle or environment mismatch")
    payload = []
    for name, expected in spec["files"].items():
        data = (root / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError("Checksum mismatch: " + name)
        payload.append(data)
    if digest(CONTRACT) != spec["files"][FILES[-1]]:
        raise ValueError("Feature contract changed")
    models = [joblib.load(io.BytesIO(data)) for data in payload[:3]]
    for key, m in zip(("binary", "family", "anomaly"), models, strict=True):
        if (
            m["features"] != selected(key)[0]
            or len(m["medians"]) != len(m["features"])
            or not np.isfinite(m["medians"]).all()
        ):
            raise ValueError("Model contract mismatch")
    return *models, json.loads(payload[3])["rules"]


def package():
    verify()
    reg = registry()
    (DOC / "feature_registry.json").write_text(json.dumps(reg, indent=2) + "\n")
    rows = [
        "# Feature registry",
        "",
        "Inputs are float32 at inference. B, F and A mean binary, family and anomaly. A dash denotes a screened candidate. See [input rules](INFERENCE.md) for validation, units, imputation, transformations and scope risks.",
        "",
        "| Key | Source or formula | Unit | Models |",
        "|---|---|---|---|",
    ]
    for k, v in reg.items():
        rows.append(
            f"| {k} | {v['source']} | {v['unit']} | {''.join(m[0].upper() for m in v['models']) or '-'} |"
        )
    (DOC / "FEATURE_REGISTRY.md").write_text("\n".join(rows) + "\n")
    DEFAULT.parent.mkdir(exist_ok=True)
    if DEFAULT.exists():
        load()
        return
    with TemporaryDirectory(dir=DEFAULT.parent) as tmp:
        stage = Path(tmp)
        for key, path in zip(FILES, PATHS[1:], strict=True):
            (stage / key).parent.mkdir(exist_ok=True)
            shutil.copyfile(path, stage / key)
        for path in (REPORT, DOC / "feature_registry.json"):
            shutil.copyfile(path, stage / "metadata" / path.name)
        (stage / "manifest.json").write_text(json.dumps(manifest(), indent=2) + "\n")
        load(stage)
        stage.rename(DEFAULT)


if __name__ == "__main__":
    package()
