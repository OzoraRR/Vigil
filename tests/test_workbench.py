import io
import json

import pytest
from fastapi.testclient import TestClient

from vigil import workbench as w


def client(path):
    return TestClient(w.create_app(path), headers={"x-vigil": "local"})


@pytest.fixture
def api(tmp_path):
    return client(tmp_path / "test.db")


def seed(api, independent=True):
    batch = {"content": w.SAMPLE, "independent": independent}
    assert api.post("/api/import?preview=true", json=batch).json()["unit"] == "s"
    assert not api.get("/api/batches").json()
    bid = api.post("/api/import", json=batch).json()
    report = api.get("/api/batches").json()[0]
    assert (report["accepted"], report["rejected"]) == (11, 1)
    items = api.get(f"/api/alerts/{bid}").json()
    assert len(items) == 5
    return items[0]["id"]


def test_restart_and_lock(api, tmp_path):
    aid = seed(api)
    detail = f"/api/detail/{aid}"
    data = api.get(detail).json()
    assert (
        "label" not in data and data["margin"] == data["score"] - data["threshold"] > 0
    )
    assert api.post(f"/api/advice/{aid}").status_code == 400
    path = f"/api/review/{aid}"
    payload = {"reviewer": "SOC", "note": "Reason", "revision": 0}
    assert api.post(path, json=payload).is_success
    assert api.post(path, json=payload).status_code == 409
    payload.update(revision=1, verdict="Inconclusive")
    assert api.post(path, json=payload | {"note": "  "}).status_code == 400
    assert api.post(path, json=payload).is_success
    assert api.post(path, json=payload).status_code == 400
    assert api.post(f"/api/advice/{aid}").json()["mode"] == "Simulation"
    saved = client(tmp_path / "test.db").get(detail).json()
    assert saved["label"] and saved["note"] == "Reason" and saved["advice"]["sources"]


def test_mapping_and_guard(api):
    assert (
        api.post(
            "/api/import",
            json={"content": "seconds,sent,received\n1,1,0", "unit": "ms"},
        ).status_code
        == 422
    )
    assert (
        api.post(
            "/api/import", json={"content": "seconds,sent,sent,received"}
        ).status_code
        == 400
    )
    assert api.post("/api/import", headers={"x-vigil": ""}, json={}).status_code == 403
    assert (
        api.post(
            "/api/import", json={"content": w.SAMPLE, "profile": "D-hybrid"}
        ).status_code
        == 400
    )
    assert api.get("/api/detail/999").status_code == 404


def test_assistance(api, monkeypatch):
    aid = seed(api, False)
    path = f"/api/advice/{aid}?live=true"
    monkeypatch.delenv("VIGIL_OLLAMA", raising=False)
    assert api.post(path).status_code == 503
    monkeypatch.setenv("VIGIL_OLLAMA", "fixture")
    answer = {
        "observation": "value",
        "hypothesis": "test",
        "missing": "time",
        "check": "context",
        "sources": ["bad"],
    }

    def fake(req, timeout):
        assert b"label" not in req.data and b"SIMULATED" not in req.data
        return io.BytesIO(json.dumps({"response": json.dumps(answer)}).encode())

    monkeypatch.setattr(
        w.urllib.request.OpenerDirector,
        "open",
        lambda self, req, timeout: fake(req, timeout),
    )
    assert api.post(path).status_code == 503
    answer.update(sources=["duration_s"])
    assert api.post(path).json()["sources"] == ["duration_s"]
    answer.clear()
    assert api.post(path).status_code == 503
    assert api.get(f"/api/detail/{aid}").is_success


def test_hybrid_import_contract(api, tmp_path, monkeypatch):
    from vigil.improve import fit

    names = w.D + w.CONTEXT
    bundle = fit(w.np.ones((256, len(names))), names, "D-hybrid", 42)
    bundle.update(threshold=0.1, model_id="fixture")
    path = tmp_path / "fixture.joblib"
    w.joblib.dump(bundle, path)
    monkeypatch.setattr(w, "MODEL", path)
    monkeypatch.setattr(
        w, "LEGACY_DIGEST", w.hashlib.sha256(path.read_bytes()).hexdigest()
    )
    fields = list(w.COLUMNS.values()) + w.META + ["Label"]
    common = ["1"] * len(w.D) + ["192.0.2.1", "192.0.2.2", "443"]
    data = io.StringIO()
    writer = w.csv.writer(data)
    writer.writerow(fields)
    for minute in ["00", "01"]:
        writer.writerow(common + [f"03/07/2017 10:{minute}", "HIDDEN"])
    bid = api.post(
        "/api/import", json={"content": data.getvalue(), "profile": "D-hybrid"}
    ).json()
    item = next(x for x in api.get(f"/api/alerts/{bid}").json() if x["record"] == 3)
    detail = api.get("/api/detail/" + str(item["id"])).json()
    assert detail["evidence"]["pair_starts"][0] == 1
    assert detail["event"] is None and "HIDDEN" not in str(detail)
    assert detail["evidence"]["duration_s"][0] == 1e-6


def test_unverified_legacy_bytes_rejected_before_loading(tmp_path, monkeypatch):
    model = tmp_path / "test.joblib"
    model.write_bytes(b"unverified")
    monkeypatch.setattr(w, "MODEL", model)
    monkeypatch.setattr(w.joblib, "load", lambda _: pytest.fail("Unverified load"))
    with pytest.raises(w.HTTPException, match="Unverified D-hybrid"):
        w.score([], True)


@pytest.mark.parametrize(
    "url",
    ["/api/detail/{}", "/api/alerts/{}", "/api/ml/{}/flows", "/api/ml/1/flows/{}"],
)
def test_ids_outside_storage_range_are_refused(api, url):
    response = api.get(url.format(2**63))
    assert response.status_code == 422
    assert str(2**63) not in response.text


def test_browser_boundary(api):
    for site in ("cross-site", "same-site"):
        blocked = api.get("/api/sample", headers={"sec-fetch-site": site})
        assert blocked.status_code == 403
        assert blocked.headers["cache-control"] == "no-store"
    assert api.get("/openapi.json").status_code == 404
    page = api.get("/api/sample", headers={"sec-fetch-site": "same-origin"})
    assert page.is_success
    assert page.headers["cross-origin-resource-policy"] == "same-origin"
    assert page.headers["cross-origin-opener-policy"] == "same-origin"
    assert "camera=()" in page.headers["permissions-policy"]


def test_stream_limit_before_decoding(api, monkeypatch):
    from vigil import http_limits

    monkeypatch.setattr(http_limits, "JSON_LIMIT", 16)
    monkeypatch.setattr(http_limits, "LEGACY_LIMIT", 64)
    for content in (b"a" * 65, iter([b"a" * 42, b"b" * 23])):
        assert api.post("/api/import", content=content).status_code == 413
    assert api.post("/api/review/1", content=b"x" * 17).status_code == 413
    assert api.post("/api/import", content=b"x" * 64).status_code == 422
    assert api.get("/api/batches").json() == []


def test_invalid_request_length(api):
    for value in ("-1", "123456789012345678901", "unknown"):
        assert (
            api.post(
                "/api/import", headers={"content-length": value}, content=b"{}"
            ).status_code
            == 400
        )
