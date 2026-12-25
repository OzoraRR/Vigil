import json

import numpy as np
import polars as pl
import pytest

from vigil import bundle
from vigil.pipeline import COLUMNS, VigilPipeline, engineer, read_csv


def sample():
    values = dict.fromkeys(COLUMNS, "1")
    values.update(
        src="192.0.2.1",
        dst="192.0.2.2",
        proto="6",
        sport="50000",
        port="443",
        duration_s="1000000",
    )
    return pl.DataFrame(
        [
            {COLUMNS[k]: v for k, v in values.items()}
            | {"Timestamp": f"03/07/2017 09:0{i}"}
            for i in range(3)
        ]
    )


def test_schema(tmp_path):
    p = tmp_path / "x.csv"
    d = sample()
    d.write_csv(p)
    expected = engineer(read_csv(p))
    assert expected["source_starts_1m"].to_list() == [0, 1, 1]
    d.select(d.columns[::-1]).with_columns(pl.lit("ATTACK").alias("Label")).write_csv(p)
    assert expected.equals(engineer(read_csv(p)))
    with pytest.raises(ValueError):
        read_csv(p, "ms")
    for invalid in [
        d.drop("Protocol"),
        d.with_columns(pl.lit("6").alias(" Protocol")),
        d.with_columns(pl.lit("-1").alias("Flow Duration")),
        d.with_columns(pl.lit("NaN").alias("Total Fwd Packets")),
    ]:
        invalid.write_csv(p)
        with pytest.raises(ValueError):
            engineer(read_csv(p))
    p.write_text("")
    with pytest.raises(ValueError):
        read_csv(p)


def test_integrity(tmp_path):
    (tmp_path / "manifest.json").write_text(json.dumps(bundle.manifest()))
    with pytest.raises(FileNotFoundError):
        bundle.load(tmp_path)
    file = tmp_path / bundle.FILES[0]
    file.parent.mkdir()
    file.write_bytes(b"invalid")
    with pytest.raises(ValueError, match="Checksum"):
        bundle.load(tmp_path)


@pytest.mark.skipif(not bundle.DEFAULT.exists(), reason="Private models unavailable")
def test_batches(tmp_path):
    p = tmp_path / "x.csv"
    sample().write_csv(p)
    pipe = VigilPipeline.load()
    a = pipe.analyze_csv(p, 1)
    b = pipe.analyze_csv(p, 3)
    np.testing.assert_allclose(a["anomaly_score"], b["anomaly_score"], rtol=1e-5)
    assert a["decision"].equals(b["decision"])
    evidence = pipe.explain(engineer(read_csv(p)), 0)
    assert sum(evidence["pca_contributions"].values()) == pytest.approx(
        a["anomaly_score"][0], rel=1e-5
    )
    assert a["family"].null_count() == int((~a["binary_positive"]).sum())
