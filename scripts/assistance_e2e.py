"""Real loopback API and local Ollama against a disposable CICIDS validation import."""

import hashlib
import json
import re
import resource
import time
from contextlib import contextmanager
from http.client import HTTPConnection
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

import polars as pl
import uvicorn

from scripts.assisted_workbench import local_assistant
from scripts.context_windows import build, counts
from scripts.packet_reference import reference
from vigil.advice import GUIDES, investigation_choices
from vigil.benchmark import export_validation
from vigil.flow_context import REFERENCE, FlowEvidence
from vigil.workbench import create_app


@contextmanager
def serve(path, assistant=None):
    server = uvicorn.Server(
        uvicorn.Config(
            create_app(path, assistant=assistant),
            host="127.0.0.1",
            port=0,
            log_level="error",
            access_log=False,
        )
    )
    thread = Thread(target=server.run, daemon=True)
    thread.start()
    try:
        for _ in range(200):
            if server.started:
                break
            time.sleep(0.05)
        assert server.started
        port = server.servers[0].sockets[0].getsockname()[1]

        def call(method, url, body=None, status=200):
            conn = HTTPConnection("127.0.0.1", port, timeout=180)
            try:
                conn.request(
                    method,
                    "/api/ml/" + url,
                    body
                    if isinstance(body, bytes) or body is None
                    else json.dumps(body),
                    {
                        "x-vigil": "local",
                        "x-filename": "PRIVATE_CASE.csv",
                        "Content-Type": "text/csv"
                        if isinstance(body, bytes)
                        else "application/json",
                    },
                )
                res = conn.getresponse()
                assert res.status == status, (res.status, status)
                assert res.getheader("Cache-Control") == "no-store"
                return json.loads(res.read())
            finally:
                conn.close()

        yield call
    finally:
        server.should_exit = True
        thread.join(10)


def snapshot(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").digest()


def run(folder):
    assert reference() == REFERENCE
    path = folder / "study.sqlite"
    csv = folder / "validation.csv"
    export_validation(csv)
    with serve(path) as call:
        payload = csv.read_bytes()
        assert call("POST", "imports?preview=true", payload)["rows"] == 425311
        assert call("POST", "imports", payload)["id"] == 1
        del payload
        totals = call("GET", "imports")[0]["stats"]["totals"]
        assert totals == {
            "ATTACK_ALERT": 83819,
            "ANOMALY_REVIEW": 6245,
            "UNFLAGGED": 335247,
        }
        print("Validation import verified", flush=True)
        frame = pl.read_parquet(
            folder / "study-flows/1.parquet",
            columns=[
                "flow_id",
                "src",
                "dst",
                "port",
                "proto",
                "clock",
                "reason",
                "decision",
                "total_packets",
            ],
        )
        idx = build(frame.rename({"clock": "start"}))
        expected = {w: counts(idx, w) for w in (60, 300, 900)}
        sample = []
        for reason in sorted(frame["reason"].unique()):
            ids = frame.filter(pl.col("reason") == reason)["flow_id"]
            sample.extend([ids[0], ids[len(ids) // 2], ids[-1]])
        assert len(set(sample)) == 15
        for fid in sample:
            url = f"1/flows/{fid}"
            call("POST", url + "/advice", status=409)
            note = {"text": "PRIVATE_NOTE", "revision": 0}
            call("POST", url, note)
            call("POST", url + "/advice", status=409)
            call("POST", url, note | {"revision": 1, "verdict": "Inconclusive"})
        assert call("POST", url + "/advice")["reasons"] == ["offline"]
    stores = [path, folder / "study-flows/1.parquet"]
    original = [snapshot(store) for store in stores]
    results = []
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    with local_assistant() as llm:
        prompts = []

        def audited(text, schema):
            assert not re.search(
                r"PRIVATE|Inconclusive|annotation|(?:\d{1,3}\.){3}\d{1,3}",
                text + json.dumps(schema),
            )
            prompts.append(True)
            return llm(text, schema)

        with serve(path, audited) as call:
            for fid in sample:
                url = f"1/flows/{fid}"
                before = call("GET", url)
                start = time.perf_counter()
                attempts = len(prompts)
                r = call(
                    "POST",
                    url + "/advice",
                    {"verdict": "PRIVATE_OVERRIDE", "evidence": "PRIVATE_OVERRIDE"},
                )
                assert "PRIVATE" not in json.dumps(r)
                elapsed = time.perf_counter() - start
                assert r["attempts"] == len(prompts) - attempts
                if r["reasons"] == ["no_match"]:
                    assert r["mode"] == "backend_only" and r["attempts"] == 0
                else:
                    assert 1 <= r["attempts"] <= 2
                assert "runtime" not in r["reasons"]
                assert before == call("GET", url)
                assert r["revision"] == 2 and r["flow"] == fid
                ev = r["evidence"]
                evidence = FlowEvidence.model_validate(ev)
                choices = [
                    (c.source, c.hypothesis) for c in investigation_choices(evidence)
                ]
                assert bool(choices) == bool(r["attempts"])
                assert ("Incomplete history" in r["missing"]) == bool(
                    evidence.incomplete
                )
                if r["mode"] == "validated_selection":
                    assert any(
                        r["sources"][0] == source
                        and r["hypothesis"] == GUIDES[lead].hypothesis
                        and r["check"] == GUIDES[lead].action
                        for source, lead in choices
                    )
                else:
                    assert not r["sources"] and r["hypothesis"] is r["check"] is None
                row = frame.row(fid - 1, named=True)
                assert ev["packets"]["observed"] == row["total_packets"]
                assert ev["detector"]["reason"] == row["reason"]
                for w, counts_table in expected.items():
                    window = ev[f"w{w}"]
                    assert [
                        window[k] for k in ("exact", "src", "dst", "unique")
                    ] == counts_table[fid - 1].tolist()
                results.append(
                    {
                        "decision": row["decision"],
                        "reason": row["reason"],
                        "mode": r["mode"],
                        "rejections": r["reasons"],
                        "attempts": r["attempts"],
                        "seconds": round(elapsed, 3),
                    }
                )
                print(results[-1], flush=True)
            stats = call("GET", "imports")[0]
            assert stats["closed"] == len(sample) and stats["stats"]["totals"] == totals
            assert [snapshot(store) for store in stores] == original
            print("SQLite and Parquet unchanged", flush=True)
            call("POST", "1/delete")
            call("POST", url + "/advice", status=404)
            assert call("GET", "imports") == [] and not list(folder.rglob("*.parquet"))
    end = resource.getrusage(resource.RUSAGE_CHILDREN)
    return {
        "totals": totals,
        "calls": len(prompts),
        "reviews": results,
        "child_cpu_seconds": round(
            end.ru_utime + end.ru_stime - usage.ru_stime - usage.ru_utime, 2
        ),
        "max_child_rss_kib_linux": end.ru_maxrss,
    }


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        report = run(Path(tmp))
    Path("docs/acceptance_e2e.json").write_text(json.dumps(report, indent=2) + "\n")
