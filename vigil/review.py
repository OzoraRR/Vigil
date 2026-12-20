"""Trace a held-out alert without displaying the source record."""

import csv
import io
from hashlib import file_digest
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import polars as pl

from vigil.experiment import SETS, features, load_bundle, matrix, score
from vigil.mapping import CIC
from vigil.parser import parse_flow
from vigil.splits import EXTRA, FIELDS


def verify_source(archive, folder):
    with archive.open("rb") as stream:
        if (
            file_digest(stream, "sha256").hexdigest()
            != (folder / "source.sha256").read_text().strip()
        ):
            raise ValueError("Archive differs from the local experiment")


def trace(archive, folder, scenario="temporal"):
    """Only use with a trusted local experiment folder."""
    verify_source(archive, folder)
    summary = (
        pl.read_csv(folder / "evaluation.csv")
        .filter(pl.col("scenario") == scenario)
        .row(0, named=True)
    )
    names = SETS[summary["id"][0]]
    model = load_bundle(folder / f"{scenario}.joblib", names)
    assert model["source_sha256"] == (folder / "source.sha256").read_text()
    alerts = pl.read_parquet(folder / f"{scenario}_alerts.parquet")
    assert alerts.height == summary["tp"] + summary["fp"]
    assert alerts["model_id"].unique().to_list() == [model["model_id"]]
    assert alerts["margin"].min() > 0
    assert alerts["threshold"].unique().to_list() == [model["threshold"]]
    alert = alerts.row(0, named=True)
    with ZipFile(archive) as z:
        (member,) = [
            name for name in z.namelist() if Path(name).name == alert["source"]
        ]
        enc = "cp1252" if "WebAttacks" in member else "utf-8-sig"
        with (
            z.open(member) as raw,
            io.TextIOWrapper(raw, encoding=enc, newline="") as file,
        ):
            rows = csv.reader(file)
            header = [v.strip() for v in next(rows)]
            row = next(r for i, r in enumerate(rows, 2) if i == alert["record"])
    original = parse_flow(row, CIC.preview(header), CIC.unit)
    values = {
        key: float(row[header.index(field)]) for key, field in (FIELDS | EXTRA).items()
    }
    values.update(original)
    x = matrix(features(pl.DataFrame([values])), names)
    np.testing.assert_allclose(score(model, x)[0], alert["score"], rtol=0, atol=1e-12)
    # Keep evidence local. Quantiles describe training data, not causal importance.
    evidence = pl.DataFrame(
        {
            "feature": names,
            "unit": [model["units"][k] for k in names],
            "observed": x[0],
            **{f"p{q}": v for q, v in zip(model["percentiles"], model["reference"])},
        }
    )
    evidence.write_csv(folder / f"{scenario}_example_evidence.csv")
    return {
        "scenario": scenario,
        "model": model["model_id"],
        "score": alert["score"],
        "threshold": alert["threshold"],
        "margin": alert["margin"],
        "outcome": "false positive"
        if row[header.index("Label")].strip() == "BENIGN"
        else "true positive",
    }
