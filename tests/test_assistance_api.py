import json
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from unittest.mock import Mock

import polars as pl
import pytest
from fastapi.testclient import TestClient

from vigil import live, ollama, workbench
from vigil.bundle import DEFAULT
from vigil.flow_context import context

requires_package = pytest.mark.skipif(
    not DEFAULT.exists(), reason="Local ML package required"
)
END = "/api/ml/1/flows/150"
HEADERS = {"x-vigil": "local"}
NOTE = {"text": "PRIVATE_NOTE", "revision": 0, "verdict": "Inconclusive"}
GOOD = json.dumps(
    {
        "source": "packets.observed",
        "value": 2005,
        "unit": "packets",
        "hypothesis": "transfer",
        "check": "transfer_logs",
    }
)


def upload(c):
    lines = live.sample().splitlines()
    data = "\n".join(
        s + (",Label" if i == 0 else ",PRIVATE_LABEL") for i, s in enumerate(lines)
    )
    r = c.post(
        "/api/ml/imports", headers={"x-filename": "PRIVATE_FILE.csv"}, content=data
    )
    assert r.is_success


@requires_package
def test_closed_scope_and_minimization(tmp_path):
    assistant = Mock(side_effect=['{"verdict":"PRIVATE_VALUE"}', GOOD])
    db = tmp_path / "a.sqlite"
    with TestClient(
        workbench.create_app(db, assistant=assistant), headers=HEADERS
    ) as c:
        upload(c)
        upload(c)
        assert c.post(END + "/advice", json={"closed": True}).status_code == 409
        assert c.post(END, json=NOTE | {"verdict": ""}).is_success
        assert c.post(END + "/advice").status_code == 409
        assert c.post(END, json=NOTE | {"revision": 1}).is_success
        assert c.post("/api/ml/2/flows/150/advice").status_code == 409
        assert c.post(END + "/advice", headers={"x-vigil": "bad"}).status_code == 403
        assistant.assert_not_called()
    with TestClient(
        workbench.create_app(db, assistant=assistant), headers=HEADERS
    ) as c:
        before = c.get(END).json()
        assert before["flow"]["annotation"] == "PRIVATE_LABEL"
        r = c.post(END + "/advice", json={"source": "PRIVATE_OVERRIDE"})
        assert r.headers["cache-control"] == "no-store"
        result = r.json()
        assert result["mode"] == "validated_selection" and result["attempts"] == 2
        assert result["reasons"] == ["policy"]
        for forbidden in [
            "PRIVATE",
            "Inconclusive",
            before["flow"]["src"],
            before["flow"]["dst"],
        ]:
            assert forbidden not in str(assistant.call_args_list)
            assert forbidden not in r.text
        assert before == c.get(END).json()
        assert c.post(END, json=NOTE | {"revision": 2}).status_code == 409
        assert c.post("/api/ml/1/flows/999/advice").status_code == 404


@requires_package
def test_does_not_hold_catalog_lock_or_return_deleted_case(tmp_path):
    started, release = Event(), Event()

    def slow(text, schema):
        started.set()
        assert release.wait(6)
        return GOOD

    with (
        TestClient(
            workbench.create_app(tmp_path / "a.sqlite", assistant=slow), headers=HEADERS
        ) as c,
        ThreadPoolExecutor(max_workers=1) as pool,
    ):
        upload(c)
        assert c.post(END, json=NOTE).is_success
        pending = pool.submit(c.post, END + "/advice")
        try:
            assert started.wait(3)
            assert c.get(END).is_success
            assert c.post(END + "/advice").json()["reasons"] == ["busy"]
            assert c.post("/api/ml/1/delete").is_success
        finally:
            release.set()
        assert pending.result(timeout=4).status_code == 404


@requires_package
def test_timeout_and_version_guard(tmp_path):
    assistant = Mock(side_effect=TimeoutError("private"))
    with TestClient(
        workbench.create_app(tmp_path / "a.sqlite", assistant=assistant),
        headers=HEADERS,
    ) as c:
        upload(c)
        assert c.post(END, json=NOTE).is_success
        r = c.post(END + "/advice").json()
        assert (
            r["attempts"] == 2
            and r["reasons"] == ["runtime", "runtime"]
            and r["mode"] == "backend_only"
        )
        assert "private" not in str(r)
        path = tmp_path / "a-flows/1.parquet"
        pl.read_parquet(path).with_columns(version=pl.lit("wrong")).write_parquet(path)
        assert c.post(END + "/advice").status_code == 409
        assert assistant.call_count == 2
        assert c.get(END).is_success


def test_nested_history_with_ties_and_date_boundary():
    frame = pl.DataFrame(
        {
            "clock": [1, 86400, 86640, 86641, 86642, 86643, 86644, 86700, 86700, 86701],
            "src": ["s", "s", "s", "s", "s", "a", "d", "s", "s", "s"],
            "dst": ["d", "d", "d", "d", "a", "d", "s", "d", "d", "d"],
            "proto": [6, 6, 6, 17, 6, 6, 6, 6, 6, 6],
            "port": [22] * 10,
            "sport": list(range(10)),
        }
    )
    w = context(frame.lazy(), frame.row(7, named=True))
    assert w["w60"].model_dump() == {
        "exact": 1,
        "src": 3,
        "dst": 3,
        "unique": 4,
        "partial": False,
    }
    assert w["w300"].unique == 5 and not w["w300"].partial
    assert w["w900"].partial and w["w900"].unique == 5


@pytest.mark.parametrize("status,size", [(302, 10), (200, 131073)])
def test_generation_does_not_follow_redirects_or_accept_oversize(
    monkeypatch, status, size
):
    connection = Mock()
    response = connection.return_value.getresponse.return_value
    response.status = status
    response.read.return_value = b"x" * size
    monkeypatch.setattr(ollama, "HTTPConnection", connection)
    with pytest.raises(RuntimeError):
        ollama.generate(11434, "synthetic", {})
    connection.assert_called_once_with("127.0.0.1", 11434, timeout=20)
    connection.return_value.close.assert_called_once()


def test_startup_fallback_when_model_is_missing_or_mismatched(monkeypatch, tmp_path):
    from scripts.assisted_workbench import optional_assistant

    monkeypatch.setenv("VIGIL_MODELS", str(tmp_path))
    with optional_assistant() as assistant:
        assert assistant is None
    (tmp_path / "qwen2.5-1.5b-instruct-q4_k_m.gguf").write_bytes(b"other model")
    with optional_assistant() as assistant:
        assert assistant is None
