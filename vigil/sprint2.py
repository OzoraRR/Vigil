"""Run the offline experiment or read its verified local reports."""

import json
import os
import tempfile
from hashlib import sha256
from pathlib import Path

import polars as pl

from vigil import experiment, review, scope, splits


def signature():
    digest = sha256()
    for module in (splits, experiment, review, scope):
        digest.update(Path(module.__file__).read_bytes())
    return digest.hexdigest()


def finish(archive, folder):
    traces = [review.trace(archive, folder, k) for k in ("temporal", "grouped")]
    pl.DataFrame(traces).write_csv(folder / "trace.csv")
    (folder / "complete.json").write_text(
        json.dumps({"code": signature(), "sklearn": experiment.sklearn.__version__})
    )


def ensure_results(archive, folder, refresh=False):
    """Reuse aggregates only. Never unpickle models from a previous run."""
    archive, folder = Path(archive), Path(folder)
    marker = folder / "complete.json"
    if marker.exists() and not refresh:
        review.verify_source(archive, folder)
        if json.loads(marker.read_text()) == {
            "code": signature(),
            "sklearn": experiment.sklearn.__version__,
        }:
            return folder
    folder.parent.mkdir(parents=True, exist_ok=True)
    target = Path(tempfile.mkdtemp(prefix="run-", dir=folder.parent))
    splits.prepare(archive, target)
    experiment.run(target)
    finish(archive, target)
    if not folder.exists():
        target.rename(folder)
        return folder
    return target


if __name__ == "__main__":
    archive = Path(
        os.environ.get(
            "VIGIL_CSV_ZIP", Path.home() / "Downloads/GeneratedLabelledFlows.zip"
        )
    )
    print(ensure_results(archive, Path("data/sprint2"), refresh=True))
