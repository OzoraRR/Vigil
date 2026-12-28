from pathlib import Path

import pytest

from scripts.release_check import forbidden


@pytest.mark.parametrize(
    "name",
    [
        "data/a.csv",
        "artifacts/run.json",
        "logs/session.txt",
        "case.parquet",
        "config/.env.local",
        "model.gguf",
        "other.csv",
        "tests/fixtures/private.csv",
        "test.sqlite-wal",
        "test.db-shm",
        "test.sqlite3-journal",
        "samples.tar.gz",
        "export.jsonl",
        "model.onnx",
        "review.removed",
        "id_ecdsa",
        "private.p12",
        "binary.joblib",
    ],
)
def test_no_private_payloads(name):
    assert forbidden(Path(name))


@pytest.mark.parametrize(
    "name", ["docs/quality_e2e.json", "tests/fixtures/demo.csv", "web/pnpm-lock.yaml"]
)
def test_release_inputs(name):
    assert not forbidden(Path(name))
