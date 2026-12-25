import numpy as np
import pytest

from vigil import end_to_end as evaluation


def test_precision_and_fpr_have_different_denominators():
    y = np.array([True, True, False, False, False])
    pred = np.array([True, False, True, False, False])
    result = evaluation.performance(y, pred)
    assert result["precision"] == result["recall"] == result["f1"] == 0.5
    assert result["fpr"] == 1 / 3
    assert result["tn"] == 2


def test_reject_changed_artifact(monkeypatch, tmp_path):
    artifact = tmp_path / "gate.joblib"
    artifact.write_bytes(b"changed")
    monkeypatch.setattr(evaluation, "PATHS", [artifact])
    with pytest.raises(ValueError, match="Frozen"):
        evaluation.verify()
