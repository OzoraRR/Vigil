import polars as pl
import pytest
from fastapi.testclient import TestClient

from vigil import live, workbench
from vigil.bundle import DEFAULT, registry


def client(path):
    return TestClient(workbench.create_app(path), headers={"x-vigil": "local"})


def test_invalid_import(tmp_path):
    with client(tmp_path / "a.db") as c:
        assert (
            c.post("/api/ml/imports?preview=true", content=b"Foo\n1").status_code == 422
        )
        assert c.get("/api/ml/imports").json() == []
        assert c.post("/api/ml/imports", content=b"Foo\n1").status_code == 422
        assert c.get("/api/ml/imports").json()[0]["error"]
        assert c.post("/api/ml/1/delete").is_success


@pytest.mark.skipif(not DEFAULT.exists(), reason="Local bundle required")
def test_real_pipeline(tmp_path):
    path = tmp_path / "a.db"
    data = "\n".join(
        line + (",Label" if i == 0 else ",PRIVATE")
        for i, line in enumerate(live.sample().splitlines())
    ).encode()
    with client(path) as c:
        assert (
            c.post("/api/ml/imports?preview=true", content=data).json()["rows"] == 150
        )
        assert c.post("/api/ml/imports", content=data).json()["id"] == 1
        file = tmp_path / "a-flows/1.parquet"
        if live.os.name == "posix":
            assert file.stat().st_mode & 0o777 == 0o600
        df = pl.read_parquet(file)
        assert set(registry()) <= set(df.columns)
        assert not list(tmp_path.rglob("*.csv"))
        stats = c.get("/api/ml/imports").json()[0]["stats"]
        assert sum(stats["totals"].values()) == 150
        assert sum(stats["families"].values()) == stats["totals"]["ATTACK_ALERT"]
        for category in live.DECISIONS:
            items = c.get(
                "/api/ml/1/flows", params={"decision": category, "size": 5}
            ).json()
            assert items["total"] == stats["totals"][category]
            assert "PRIVATE" not in str(items)
        fid = items["rows"][0]["flow_id"]
        url = f"/api/ml/1/flows/{fid}"
        assert "annotation" not in c.get(url).json()["flow"]
        payload = {"revision": 0, "text": "Manual check"}
        assert c.post(url, json=payload).is_success
        assert c.post(url, json=payload).status_code == 409
    with client(path) as c:
        assert c.get(url).json()["review"]["note"] == "Manual check"
        assert c.get("/api/ml/imports").json()[0]["manual"] == 1
        assert c.post(
            url, json=payload | {"verdict": "Benign", "revision": 1}
        ).is_success
        assert c.get(url).json()["flow"]["annotation"] == "PRIVATE"
        assert c.post(url, json=payload | {"revision": 2}).status_code == 409
        assert c.get("/api/ml/1/flows?status=Closed").json()["total"] == 1
        assert c.post("/api/ml/1/delete").is_success
        assert not file.exists()
        assert c.get(url).status_code == 404
        assert not c.get("/api/ml/imports").json()


def csv_rows():
    return live.sample().splitlines()[:4]


@pytest.mark.parametrize(
    ("key", "value", "message"),
    [
        ("duration_s", "-1", "Flow Duration"),
        ("duration_s", "NaN", "Flow Duration"),
        ("fwd_packets", "2.5", "packet counts"),
        ("bwd_packets", "", "packet counts"),
        ("src", "private-value", "Source IP"),
        ("dst", " ", "Destination IP"),
        ("sport", "65536", "Source Port"),
        ("port", "-1", "Destination Port"),
        ("proto", "256", "Protocol"),
        ("time", "03/08/2017 10:00", "Timestamp"),
        ("time", "", "Timestamp"),
    ],
)
def test_import_row_error(tmp_path, key, value, message):
    rows = csv_rows()
    fields = rows[2].split(",")
    fields[list(live.COLUMNS).index(key)] = value
    rows[2] = ",".join(fields)
    with client(tmp_path / "a.db") as c:
        r = c.post("/api/ml/imports?preview=true", content="\n".join(rows).encode())
        assert r.status_code == 422
        assert "Row 3" in r.text and message in r.text
        assert "private-value" not in r.text
        assert c.get("/api/ml/imports").json() == []


def test_import_structure(tmp_path, monkeypatch):
    header, *rows = csv_rows()
    data = "\n".join([header, *rows]).encode()
    with client(tmp_path / "a.db") as c:
        url = "/api/ml/imports?preview=true"
        for bad, msg in [
            ("", "header"),
            (header, "No flow records"),
            (header + ", Protocol", "Duplicate columns"),
            (header + ", Label,Label", "Duplicate columns"),
            (header.replace("Protocol", "other"), "Missing columns"),
            (header + "\n" + rows[0] + ",junk", "Row 2"),
            (header + "\n" + rows[0] + "\n\n" + rows[1], "Row 3"),
            (header + '\n"unclosed', "Invalid CSV"),
        ]:
            r = c.post(url, content=bad.encode())
            assert r.status_code == 422 and msg in r.text
        valid = "\ufeff" + header + ",Label\n" + rows[0] + ',"hidden, label"'
        r = c.post(url, content=valid.encode())
        assert r.json()["rows"] == 1 and "hidden" not in r.text
        monkeypatch.setattr(live, "MAX_ROWS", 2)
        assert c.post(url, content=data).status_code == 413
        monkeypatch.setattr(live, "LIMIT", 10)
        assert c.post(url, content=data).status_code == 413
        assert not c.get("/api/ml/imports").json()


@pytest.mark.skipif(not DEFAULT.exists(), reason="Local bundle required")
def test_storage_failure_and_recovery(tmp_path, monkeypatch):
    def fail_write(self, path, **kwargs):
        path.write_bytes(b"partial")
        raise OSError("disk full")

    data = live.sample().encode()
    folder = tmp_path / "a-flows"
    with client(tmp_path / "a.db") as c:
        assert c.post("/api/ml/imports", content=data).is_success
        with monkeypatch.context() as patch:
            patch.setattr(pl.DataFrame, "write_parquet", fail_write)
            r = c.post("/api/ml/imports", content=data)
            assert r.status_code == 503 and "disk space" in r.text
        assert len(c.get("/api/ml/imports").json()) == 1
        path = folder / "1.parquet"
        assert list(folder.iterdir()) == [path]
        saved = path.rename(folder / "1.removed")
        assert "Missing" in c.get("/api/ml/imports").json()[0]["error"]
        assert c.get("/api/ml/1/flows").status_code == 409
    with client(tmp_path / "a.db") as c:
        assert path.exists() and not saved.exists()
        assert not c.get("/api/ml/imports").json()[0]["error"]
        assert c.get("/api/ml/1/flows").json()["total"] == 150


@pytest.mark.skipif(not DEFAULT.exists(), reason="Local bundle required")
def test_delete_permissions(tmp_path, monkeypatch):
    path = tmp_path / "a.db"
    parquet = tmp_path / "a-flows/1.parquet"

    def denied(*args, **kwargs):
        raise PermissionError

    with client(path) as c:
        assert c.post("/api/ml/imports", content=live.sample().encode()).is_success
        with monkeypatch.context() as patch:
            patch.setattr(type(parquet), "replace", denied)
            r = c.post("/api/ml/1/delete")
            assert r.status_code == 503 and "cancelled" in r.text
        assert parquet.exists() and c.get("/api/ml/1/flows").is_success
        with monkeypatch.context() as patch:
            patch.setattr(type(parquet), "unlink", denied)
            r = c.post("/api/ml/1/delete")
            assert r.status_code == 503 and "restart" in r.text
        assert not c.get("/api/ml/imports").json()
        assert parquet.with_suffix(".removed").exists()
    with client(path):
        assert not list(parquet.parent.iterdir())


@pytest.mark.skipif(not DEFAULT.exists(), reason="Local bundle required")
def test_queue_filters_and_order(tmp_path):
    data = live.sample().encode()
    with client(tmp_path / "queue.db") as c:
        assert c.post("/api/ml/imports", content=data).is_success
        url = "/api/ml/1/flows"

        def query(q="", **params):
            response = c.post(url, params={"size": 200, **params}, json=q)
            assert response.is_success, response.text
            return response.json()

        rows = query()["rows"]
        assert len(rows) == 150 and all("annotation" not in r for r in rows)
        assert query(" #42 ")["rows"][0]["flow_id"] == 42
        for invalid in ("#", "#00042", "#-1", "#１２", "#" + "9" * 90):
            assert query(invalid, page=50) == {"rows": [], "total": 0, "page": 0}
        assert query("ip:198.51.100.8")["total"] == 112
        assert query("ip:192.0.2.1")["total"] < query("192.0.2.1")["total"]
        assert query("port:50000")["total"] == 1
        assert query("port:443")["total"] == sum(r["port"] == "443" for r in rows)
        assert c.post(url, json="port:65536").status_code == 422
        assert query(".*")["total"] == 0
        assert query(reason="PCA_ONLY")["total"] == 106
        assert query(proto="Other")["total"] == 0
        filtered = query(
            "port:443",
            proto="6",
            hour=5 * 24 + 9,
            decision="ANOMALY_REVIEW",
            status="Open",
        )
        assert (
            filtered["total"]
            == sum(
                r["port"] == "443"
                and r["proto"] == "6"
                and r["clock"] // 3600 == 129
                and r["decision"] == "ANOMALY_REVIEW"
                for r in rows
            )
            > 0
        )
        for sort, key in [
            ("Newest", "clock"),
            ("Oldest", "clock"),
            ("Probability", "binary_probability"),
            ("PCA error", "anomaly_score"),
        ]:
            expected = sorted(
                rows,
                key=lambda r: (r[key] if sort == "Oldest" else -r[key], r["flow_id"]),
            )
            assert query(sort=sort, size=25, page=1)["rows"] == expected[25:50]
        assert query(page=500, size=25)["page"] == 5
        assert query("#999999", page=2) == {"rows": [], "total": 0, "page": 0}
        # Simulate a suppressed family prediction and a protocol outside TCP/UDP/ICMP.
        file = tmp_path / "queue-flows/1.parquet"
        frame = pl.read_parquet(file)
        frame.with_columns(
            pl.when(pl.col("decision") == "UNFLAGGED")
            .then(pl.lit("DoS"))
            .otherwise(pl.col("family"))
            .alias("family"),
            pl.when(pl.col("flow_id") == 1)
            .then(pl.lit("47"))
            .otherwise(pl.col("proto"))
            .alias("proto"),
        ).write_parquet(file)
        assert query(proto="Other")["total"] == 1
        assert query(family="DoS")["total"] == 6
        assert query(family="DoS", decision="UNFLAGGED")["total"] == 0
        assert c.post(
            url + "/150", json={"text": "Checked", "verdict": "Benign", "revision": 0}
        ).is_success
        priority = query(sort="Open first")["rows"]
        assert priority[:111] == query(status="Open")["rows"]
        assert priority[111]["flow_id"] == 150 and priority[111]["review"] == "Closed"
        assert query(status="Unreviewed")["total"] == 38


@pytest.mark.skipif(not DEFAULT.exists(), reason="Local bundle required")
def test_review_evidence_and_lock(tmp_path, monkeypatch):
    data = "\n".join(
        row + (",Label" if i == 0 else ",SECRET_ANNOTATION")
        for i, row in enumerate(live.sample().splitlines())
    ).encode()
    with client(tmp_path / "review.db") as c:
        for bid in (1, 2):
            assert c.post("/api/ml/imports", content=data).json()["id"] == bid
        base = "/api/ml/1/flows"
        for decision in live.DECISIONS:
            row = c.get(base, params={"decision": decision, "size": 1}).json()["rows"][
                0
            ]
            info = c.get(f"{base}/{row['flow_id']}").json()
            assert "SECRET_ANNOTATION" not in str(info)
            assert set(info["units"]) == set(info["features"]) == set(registry())
            assert info["units"]["duration_s"] == "s"
            parts = info["pca_contributions"]
            assert len(parts) == 60 and min(parts.values()) >= 0
            assert sum(parts.values()) == pytest.approx(row["anomaly_score"], rel=1e-4)
        url = f"{base}/2"
        for invalid in [
            {"revision": 0, "text": "   ", "verdict": "Benign"},
            {"revision": 0, "text": "Invalid", "verdict": "Attack"},
            {"revision": 0, "text": "x" * 10001},
        ]:
            assert c.post(url, json=invalid).status_code == 422
        assert c.get(url).json()["review"] is None
        assert c.post(url, json={"text": "Saved", "revision": 0}).is_success
        assert "SECRET_ANNOTATION" not in c.get(url).text
        assert (
            c.post(
                url, json={"text": "Old edit", "revision": 0, "verdict": "Benign"}
            ).status_code
            == 409
        )
        assert c.get(url).json()["review"]["note"] == "Saved"
        assert c.post(
            url, json={"text": "Reviewed", "revision": 1, "verdict": "Suspicious"}
        ).is_success
        assert c.get(url).json()["flow"]["annotation"] == "SECRET_ANNOTATION"
        assert (
            c.post(
                url, json={"text": "Replace", "revision": 2, "verdict": "Benign"}
            ).status_code
            == 409
        )
        assert "SECRET_ANNOTATION" not in c.get(base).text
        assert "SECRET_ANNOTATION" not in c.get("/api/ml/2/flows/2").text
        assert c.get("/api/ml/2/flows/2").json()["review"] is None

        class Mismatch:
            def pca_contributions(self, frame):
                return {"duration_s": 100000.0}

        monkeypatch.setattr(live, "pipeline", Mismatch)
        archived = c.get(url).json()
        assert archived["pca_contributions"] is None
        assert archived["review"]["verdict"] == "Suspicious"
