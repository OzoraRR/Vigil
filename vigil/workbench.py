"""Single-user loopback investigation service."""

import csv
import hashlib
import io
import json
import os
import sqlite3
import urllib.request
from contextlib import closing
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal

import joblib
import numpy as np
import polars as pl
import sklearn
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from sklearn.ensemble import IsolationForest
from starlette.middleware.trustedhost import TrustedHostMiddleware

from vigil.context import CONTEXT, counts
from vigil.http_limits import BodyLimit
from vigil.improve import VERSION, D, cutoff, predict
from vigil.mapping import CIC, Mapping
from vigil.parser import parse_flow
from vigil.splits import EXTRA, FIELDS, timestamp

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = (ROOT / "tests/fixtures/demo.csv").read_text()
COLUMNS = FIELDS | EXTRA
META = ["Source IP", "Destination IP", "Destination Port", "Timestamp"]
MODEL = ROOT / "data/sprint21/r1/selected.joblib"


# The legacy profile is optional. Verify the exact bytes that will be loaded.
LEGACY_DIGEST = "8d607fce76e7f598d72c60d72b800a2ba89d5ac027b08f5ff4790fd313d3532d"


RecordID = Annotated[int, Field(gt=0, lt=2**63)]


class Batch(BaseModel):
    content: str = Field(max_length=8000000)
    profile: Literal["mapped", "CIC", "D-hybrid"] = "mapped"
    duration: str = "seconds"
    forward: str = "sent"
    backward: str = "received"
    unit: Literal["us", "s"] = "s"
    independent: bool = True


class Review(BaseModel):
    note: str = Field(max_length=4000)
    verdict: Literal["", "Benign", "Suspicious", "Inconclusive"] = ""
    reviewer: str = Field(min_length=1, max_length=64)
    revision: int = Field(ge=0, lt=2**63 - 1)


class Advice(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    observation: str = Field(min_length=1, max_length=500)
    hypothesis: str = Field(min_length=1, max_length=500)
    missing: str = Field(min_length=1, max_length=500)
    check: str = Field(min_length=1, max_length=500)
    sources: list[str] = Field(min_length=1, max_length=8)


def require(ok, msg):
    if not ok:
        raise HTTPException(400, msg)


@lru_cache
def demo():
    rng = np.random.default_rng(42)
    x = rng.lognormal([-0.5, 2, 1.8], [0.65, 0.45, 0.55], (2500, 3))
    x[:, 1:] = x[:, 1:].round()
    m = IsolationForest(random_state=42, n_estimators=64).fit(x[:2000])
    return (
        m,
        cutoff(-m.score_samples(x[2000:]), 0.01),
        np.percentile(x[:2000], [50, 95], axis=0),
    )


def score(rows, hybrid):
    if not hybrid:
        m, t, ref = demo()
        names = list(FIELDS)[:3]
        x = np.array([[r[k] for k in names] for r in rows])
        return "Synthetic IF · v1", names, x, -m.score_samples(x), t, ref
    require(MODEL.is_file(), "Generate the local D-hybrid bundle first.")
    payload = MODEL.read_bytes()
    require(
        hashlib.sha256(payload).hexdigest() == LEGACY_DIGEST,
        "Unverified D-hybrid bundle.",
    )
    b = joblib.load(io.BytesIO(payload))
    names = D + CONTEXT
    require(
        b["version"] == VERSION
        and b["key"] == "D-hybrid"
        and b["prep"]["names"] == names
        and b["sklearn"] == sklearn.__version__,
        "Incompatible model",
    )
    frame = (
        pl.DataFrame(rows)
        .with_row_index("seq")
        .with_columns(pl.lit(0).alias("temporal"))
    )
    x = frame.hstack(counts(frame, 1)).select(names).to_numpy()
    return b["model_id"], names, x, predict(b, x), b["threshold"], b["reference"][1:3]


def parse(batch, preview):
    reader = csv.reader(io.StringIO(batch.content), strict=True)
    h = [v.strip() for v in next(reader, [])]
    hybrid = batch.profile == "D-hybrid"
    m = (
        Mapping(batch.duration, batch.unit, batch.forward, batch.backward)
        if batch.profile == "mapped"
        else CIC
    )
    indices = m.preview(h)
    require(
        all(h[i] and h[i].lower() != "label" for i in indices.values()),
        "Invalid mapping",
    )
    if hybrid:
        for field in [*COLUMNS.values(), *META]:
            require(h.count(field) == 1, f"Expected one {field}")
        extra = {k: h.index(v) for k, v in COLUMNS.items() if k not in indices}
    info = {
        "mapping": {k: h[v] for k, v in indices.items()} | (COLUMNS if hybrid else {}),
        "unit": m.unit,
        "profile": batch.profile,
        "version": 1,
    }
    if preview:
        return info
    rows = []
    errors = []
    refs = []
    for i, row in enumerate(reader, 2):
        require(i <= 10001, "Limit 10,000 records per interactive batch")
        try:
            if len(row) != len(h):
                raise ValueError("Unexpected column count")
            values = parse_flow(row, indices, m.unit)
            if hybrid:
                for k, j in extra.items():
                    values[k] = float(row[j])
                src, dst, port, event = [row[h.index(k)].strip() for k in META]
                start = timestamp(event)
                if not src or not dst or not 0 <= int(port) <= 65535:
                    raise ValueError()
                values.update(
                    src=src, dst=dst, port=port, day=start // 86400, minute=start // 60
                )
            if any(
                not 0 <= v <= 1e30 for v in values.values() if not isinstance(v, str)
            ):
                raise ValueError()
            rows.append(values)
            refs.append(
                (
                    i,
                    row[h.index("Label")][:100] if h.count("Label") == 1 else None,
                    event if hybrid else None,
                )
            )
        except (ValueError, OverflowError) as exc:
            errors.append([i, getattr(exc, "code", "Invalid fields")])
    info.update(
        accepted=len(rows),
        rejected=len(errors),
        errors=errors,
        sha256=hashlib.sha256(batch.content.encode()).hexdigest(),
    )
    alerts = []
    if rows:
        model, names, x, scores, t, ref = score(rows, hybrid)
        info.update(model=model, threshold=float(t))
        for j in np.flatnonzero(scores > t):
            i, label, event = refs[j]
            evidence = {
                k: [float(v) for v in triple]
                for k, triple in zip(names, zip(x[j], *ref))
            }
            alerts.append(
                (
                    {
                        "record": i,
                        "event": event,
                        "model": model,
                        "score": float(scores[j]),
                        "threshold": float(t),
                        "margin": float(scores[j] - t),
                        "evidence": evidence,
                    },
                    label,
                )
            )
    return info, alerts


class LocalOnly(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise OSError("Local generation redirects are disabled")


def assist(evidence, live):
    key = max(evidence, key=lambda k: evidence[k][0] / max(0.001, evidence[k][2]))
    if not live:
        return Advice(
            observation=f"{key} measured {evidence[key][0]:.3g} against P95 {evidence[key][2]:.3g}.",
            hypothesis="A scheduled transfer could explain unusual activity.",
            missing="Host purpose and surrounding traffic.",
            check="Compare nearby flows and approved jobs.",
            sources=[key],
        )
    model = os.getenv("VIGIL_OLLAMA")
    if not model:
        raise HTTPException(
            503, "Local AI unavailable. Manual review remains available."
        )
    payload = {
        "model": model,
        "stream": False,
        "format": Advice.model_json_schema(),
        "prompt": "Triage these numeric observations. Values are observed, median, P95. Cite only provided field keys in sources. No verdict. "
        + json.dumps(evidence),
    }
    try:
        req = urllib.request.Request(
            "http://127.0.0.1:11434/api/generate",
            json.dumps(payload).encode(),
            {"Content-Type": "application/json"},
        )
        # Keep evidence on loopback even when a proxy or redirect is configured.
        opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({}), LocalOnly()
        )
        with opener.open(req, timeout=20) as response:
            result = Advice.model_validate_json(
                json.loads(response.read(65536))["response"]
            )
        if not set(result.sources) <= set(evidence):
            raise ValueError()
        return result
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(503, "Local AI failed validation or timed out.") from exc


def create_app(path=ROOT / "data/vigil.sqlite", *, assistant=None):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if os.name == "posix":
        if path.parent == ROOT / "data":
            path.parent.chmod(0o700, follow_symlinks=False)
        # Restrict the single-user catalog before SQLite writes any review data.
        fd = os.open(path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
        try:
            os.fchmod(fd, 0o600)
        finally:
            os.close(fd)

    def connect():
        db = sqlite3.connect(path)
        db.row_factory = sqlite3.Row
        return db

    with closing(connect()) as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS batches(id INTEGER PRIMARY KEY, info TEXT, independent INTEGER, created DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS alerts(id INTEGER PRIMARY KEY,batch INTEGER,payload TEXT,label TEXT,note TEXT DEFAULT '',verdict TEXT DEFAULT '',reviewer TEXT DEFAULT 'Analyst',revision INTEGER DEFAULT 0,updated TEXT,advice TEXT);
        """)
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(BodyLimit)
    app.add_middleware(
        TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"]
    )

    @app.middleware("http")
    async def local(request: Request, call_next):
        headers = request.headers
        origin = f"{request.scope['scheme']}://{headers.get('host', '')}"
        if (
            len(headers.getlist("host")) != 1
            or headers.getlist("sec-fetch-site") not in ([], ["same-origin"], ["none"])
            or headers.getlist("origin") not in ([], [origin])
            or (request.method == "POST" and headers.getlist("x-vigil") != ["local"])
        ):
            response = JSONResponse({}, 403)
        else:
            response = await call_next(request)
        response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
        response.headers["Cross-Origin-Opener-Policy"] = "same-origin"
        response.headers["Permissions-Policy"] = (
            "camera=(), microphone=(), geolocation=()"
        )
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; connect-src 'self'; style-src 'self' 'unsafe-inline'; "
            "object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
        )
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Frame-Options"] = "DENY"
        return response

    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        return JSONResponse({"detail": "Check input fields and file size."}, 422)

    @app.get("/api/sample")
    def sample():
        return SAMPLE

    @app.post("/api/import")
    def ingest(batch: Batch, preview: bool = False):
        try:
            result = parse(batch, preview)
        except (ValueError, csv.Error) as exc:
            raise HTTPException(400, str(exc)) from exc
        if preview:
            return result
        info, alerts = result
        with closing(connect()) as db, db:
            bid = db.execute(
                "INSERT INTO batches(info,independent) VALUES(?,?)",
                (json.dumps(info), batch.independent),
            ).lastrowid
            db.executemany(
                "INSERT INTO alerts(batch,payload,label) VALUES(?,?,?)",
                [(bid, json.dumps(a), label) for a, label in alerts],
            )
        return bid

    @app.get("/api/batches")
    def batches():
        with closing(connect()) as db:
            return [
                dict(
                    id=r["id"],
                    created=r["created"],
                    independent=r["independent"],
                    **json.loads(r["info"]),
                )
                for r in db.execute("SELECT * FROM batches ORDER BY id DESC")
            ]

    @app.get("/api/alerts/{bid}")
    def queue(bid: RecordID):
        with closing(connect()) as db:
            return [
                {
                    "id": r["id"],
                    "verdict": r["verdict"],
                    "record": r["record"],
                    "score": r["score"],
                }
                for r in db.execute(
                    "SELECT id,verdict,json_extract(payload,'$.record') record,json_extract(payload,'$.score') score FROM alerts WHERE batch=? ORDER BY score DESC",
                    (bid,),
                )
            ]

    def get(db, aid):
        r = db.execute(
            "SELECT a.*,b.independent FROM alerts a JOIN batches b ON a.batch=b.id WHERE a.id=?",
            (aid,),
        ).fetchone()
        if not r:
            raise HTTPException(404, "Unknown alert")
        return dict(r)

    @app.get("/api/detail/{aid}")
    def detail(aid: RecordID):
        with closing(connect()) as db:
            r = get(db, aid)
        if not r["verdict"]:
            r.pop("label")
        r.update(json.loads(r.pop("payload")))
        if r["independent"] and not r["verdict"]:
            r["event"] = None
        r["advice"] = json.loads(r["advice"]) if r["advice"] else None
        return r

    @app.post("/api/review/{aid}")
    def review(aid: RecordID, item: Review):
        require(
            item.reviewer.strip() and (not item.verdict or item.note.strip()),
            "Provide reviewer and rationale",
        )
        with closing(connect()) as db, db:
            r = get(db, aid)
            require(not r["verdict"], "Review already closed")
            if not db.execute(
                "UPDATE alerts SET note=?,verdict=?,reviewer=?,revision=revision+1,updated=CURRENT_TIMESTAMP WHERE id=? AND revision=? AND verdict=''",
                (item.note, item.verdict, item.reviewer, aid, item.revision),
            ).rowcount:
                raise HTTPException(409, "Reload the changed review")
        return detail(aid)

    @app.post("/api/advice/{aid}")
    def advice(aid: RecordID, live: bool = False):
        with closing(connect()) as db, db:
            r = get(db, aid)
            require(
                not r["independent"] or r["verdict"],
                "Save an independent verdict first",
            )
            result = dict(
                mode=os.getenv("VIGIL_OLLAMA") if live else "Simulation",
                **assist(json.loads(r["payload"])["evidence"], live).model_dump(),
            )
            db.execute(
                "UPDATE alerts SET advice=? WHERE id=?", (json.dumps(result), aid)
            )
            return result

    from vigil.live import api

    app.include_router(api(path, assistant=assistant))

    if (ROOT / "web/dist").exists():
        app.mount("/", StaticFiles(directory=ROOT / "web/dist", html=True))
    return app
