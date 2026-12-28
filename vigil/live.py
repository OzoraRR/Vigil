"""Local ML workbench. SQLite owns the catalog and reviews, Parquet the flow data."""

import csv
import io
import json
import math
import os
import sqlite3
from contextlib import closing, contextmanager
from dataclasses import asdict
from functools import lru_cache
from ipaddress import ip_address
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Lock
from typing import Annotated, Literal

import polars as pl
from fastapi import APIRouter, Body, HTTPException, Query, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import Response
from pydantic import BaseModel, Field

from vigil import advice, flow_context
from vigil.bundle import VERSION, registry
from vigil.pipeline import COLUMNS, VigilPipeline, engineer, read_csv
from vigil.splits import timestamp

LIMIT = 128 * 1024 * 1024
DECISIONS = ["ATTACK_ALERT", "ANOMALY_REVIEW", "UNFLAGGED"]
META = [
    "flow_id",
    "src",
    "dst",
    "port",
    "sport",
    "proto",
    "clock",
    "decision",
    "family",
    "binary_probability",
    "anomaly_score",
    "anomaly_threshold",
    "reason",
]


RecordID = Annotated[int, Field(gt=0, lt=2**63)]


class Review(BaseModel):
    text: str = Field(max_length=10000)
    verdict: Literal["", "Benign", "Suspicious", "Inconclusive"] = ""
    revision: int = Field(ge=0, lt=2**63 - 1)


@lru_cache(maxsize=1)
def pipeline():
    try:
        return VigilPipeline.load(
            Path(__file__).resolve().parents[1] / "artifacts" / f"vigil-ml-v{VERSION}"
        )
    except Exception as exc:
        raise HTTPException(
            503, "ML bundle unavailable or incompatible. Verify the local package."
        ) from exc


@lru_cache(maxsize=1)
def feature_units():
    return {name: info["unit"] for name, info in registry().items()}


def pca_evidence(row):
    """Keep archived reviews readable if optional decomposition is unavailable."""
    if row["version"] != VERSION:
        return None
    try:
        frame = pl.DataFrame(
            {key: [row[key]] for key in feature_units()},
            schema_overrides=dict.fromkeys(feature_units(), pl.Float32),
        )
        parts = pipeline().pca_contributions(frame)
    except (HTTPException, ValueError, TypeError, KeyError, pl.exceptions.PolarsError):
        return None
    if not all(math.isfinite(v) and v >= 0 for v in parts.values()) or not math.isclose(
        sum(parts.values()), row["anomaly_score"], rel_tol=1e-4, abs_tol=1e-8
    ):
        return None
    return dict(sorted(parts.items(), key=lambda item: item[1], reverse=True))


def sample():
    stream = io.StringIO()
    w = csv.writer(stream)
    w.writerow(COLUMNS.values())
    for i in range(150):
        n = [1, 20, 2, 500, 12, 2000][i % 6]
        row = dict.fromkeys(COLUMNS, 0)
        row.update(
            src=f"192.0.2.{i % 30 + 1}",
            dst="198.51.100.8",
            sport=50000 + i,
            port=443 if i % 3 else 53,
            proto=6 if i % 3 else 17,
            time=f"05/07/2017 {9 + i // 60:02}:{i % 60:02}:00",
            duration_s=10000 + i * 500,
            fwd_packets=n,
            bwd_packets=i % 8,
            fwd_bytes=n * 60,
            bwd_bytes=(i % 8) * 80,
            fwd_mean=60,
            fwd_max=60,
            fwd_min=60,
            bwd_max=80,
            syn=i % 2,
            ack=i % 2,
        )
        if i % 4 == 0:
            row = dict.fromkeys(COLUMNS, 0) | {
                "src": f"192.0.2.{i + 1}",
                "dst": "198.51.100.9",
                "sport": 50000 + i,
                "port": 53,
                "proto": 17,
                "time": row["time"],
                "duration_s": 300,
                "fwd_packets": 2,
                "bwd_packets": 2,
                "fwd_bytes": 80,
                "bwd_bytes": 160,
                "fwd_mean": 40,
                "fwd_min": 40,
                "fwd_max": 40,
                "bwd_mean": 80,
                "bwd_min": 80,
                "bwd_max": 80,
                "length_mean": 56,
                "length_std": 22,
                "iat_mean": 100,
                "iat_max": 298,
                "iat_std": 170,
                "fwd_iat": 1,
                "bwd_iat": 1,
            }
        w.writerow(row.values())
    return stream.getvalue()


MAX_ROWS = 500_000


def inspect_csv(data):
    """Check record boundaries before projection can hide malformed extra fields."""
    with io.TextIOWrapper(
        io.BytesIO(data), encoding="utf-8-sig", errors="replace", newline=""
    ) as stream:
        reader = csv.reader(stream, strict=True)
        try:
            header = [v.strip() for v in next(reader, [])]
            if not header or reader.line_num != 1:
                raise HTTPException(
                    422, "Use one CSV header line followed by flow records."
                )
            missing = [v for v in COLUMNS.values() if v not in header]
            repeated = [v for v in [*COLUMNS.values(), "Label"] if header.count(v) > 1]
            issues = []
            if missing:
                issues.append("Missing columns: " + ", ".join(missing))
            if repeated:
                issues.append("Duplicate columns: " + ", ".join(repeated))
            if issues:
                raise HTTPException(422, ". ".join(issues))
            count = 0
            for count, record in enumerate(reader, 1):
                if count > MAX_ROWS:
                    raise HTTPException(413, "Limit 500,000 rows per import.")
                if len(record) != len(header):
                    raise HTTPException(
                        422,
                        f"Row {count + 1}: expected {len(header)} fields, received {len(record)}. Check commas, quotes and empty rows.",
                    )
        except csv.Error as exc:
            raise HTTPException(
                422,
                f"Invalid CSV near line {reader.line_num}. Check quoting and field lengths.",
            ) from exc
    if not count:
        raise HTTPException(422, "No flow records after the header.")
    return header, count


def explain_invalid(raw):
    """Diagnose rejected records only. Never echo input values in stored errors."""
    examples = []
    for index, row in enumerate(
        raw.select(
            "duration_s",
            "fwd_packets",
            "bwd_packets",
            "src",
            "dst",
            "sport",
            "port",
            "proto",
            "time",
        ).iter_rows(),
        2,
    ):
        duration, fwd, bwd, src, dst, sport, port, proto, time = row
        reason = "Flow Duration must be finite and nonnegative in microseconds"
        try:
            d = float(duration)
            if not math.isfinite(d) or d < 0:
                raise ValueError
            reason = "Use nonnegative integer packet counts with a positive total"
            f, b = float(fwd), float(bwd)
            if not f.is_integer() or not b.is_integer() or min(f, b) < 0 or f + b <= 0:
                raise ValueError
            for field, value in (("Source IP", src), ("Destination IP", dst)):
                reason = f"Check {field}"
                ip_address(value)
            for field, value, limit in (
                ("Source Port", sport, 65535),
                ("Destination Port", port, 65535),
                ("Protocol", proto, 255),
            ):
                reason = f"{field} must be an integer from 0 to {limit}"
                if (
                    not value
                    or not value.isascii()
                    or not value.isdecimal()
                    or int(value) > limit
                ):
                    raise ValueError
            reason = "Use Timestamp DD/MM/YYYY HH:MM[:SS], 3–7 July 2017"
            timestamp(time or "")
        except (ValueError, TypeError, OverflowError):
            examples.append(f"Row {index}: {reason}.")
            if len(examples) == 3:
                break
    return " ".join(examples)


def prepare(data):
    header, count = inspect_csv(data)
    raw = None
    try:
        raw = read_csv(data)
        if len(raw) != count:
            raise HTTPException(
                422, "CSV record count mismatch. Check quoting and empty rows."
            )
        x = engineer(raw)
        if "Label" in header:
            label = (
                pl.read_csv(
                    data,
                    has_header=False,
                    skip_rows=1,
                    infer_schema=False,
                    encoding="utf8-lossy",
                    columns=[header.index("Label")],
                )
                .to_series()
                .str.strip_chars()
                .str.slice(0, 120)
            )
        else:
            label = pl.lit(None, dtype=pl.String)
        meta = raw.select("src", "dst", "sport", "port", "proto", "time").with_columns(
            pl.col("time")
            .map_elements(timestamp, return_dtype=pl.Int64)
            .alias("clock"),
            label.alias("annotation"),
        )
        return meta, x
    except (
        ValueError,
        TypeError,
        csv.Error,
        pl.exceptions.PolarsError,
        OverflowError,
    ) as exc:
        msg = explain_invalid(raw) if raw is not None else ""
        raise HTTPException(
            422,
            msg
            or "Check CSV structure, endpoint fields and CIC July 3–7 2017 timestamps.",
        ) from exc


def summary(df):
    def counts(k):
        return dict(df.drop_nulls(k).group_by(k).len().iter_rows())

    timeline = (
        df.group_by((pl.col("clock") // 3600).alias("hour"), "decision")
        .len()
        .sort("hour")
    )
    return {
        "totals": counts("decision"),
        "families": dict(
            df.filter(pl.col("decision") == "ATTACK_ALERT")
            .group_by("family")
            .len()
            .iter_rows()
        ),
        "hours": timeline.to_dicts(),
        "start": df["clock"].min(),
        "end": df["clock"].max(),
    }


def api(dbfile, *, assistant=None):
    router = APIRouter(prefix="/api/ml")
    folder = dbfile.parent / (dbfile.stem + "-flows")
    folder.mkdir(exist_ok=True, mode=0o700)
    if os.name == "posix":
        folder.chmod(0o700, follow_symlinks=False)
        for entry in folder.iterdir():
            if entry.stem.isdecimal() and entry.suffix in {".parquet", ".removed"}:
                entry.chmod(0o600, follow_symlinks=False)
    lock = Lock()
    generating = Lock()

    @contextmanager
    def db(*, read_only=False):
        with closing(sqlite3.connect(dbfile, timeout=30)) as conn, conn:
            if read_only:
                conn.execute("PRAGMA query_only=ON")
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys=ON")
            yield conn

    def file(bid):
        return folder / f"{int(bid)}.parquet"

    with db() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS ml_imports(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT NOT NULL,created DEFAULT CURRENT_TIMESTAMP,version TEXT,rows INTEGER,stats TEXT,error TEXT);
        CREATE TABLE IF NOT EXISTS ml_reviews(batch INTEGER REFERENCES ml_imports(id) ON DELETE CASCADE,flow INTEGER,note TEXT,verdict TEXT,manual INTEGER,revision INTEGER,updated TEXT,PRIMARY KEY(batch,flow));
        """)
        for trash in folder.glob("*.removed"):
            if trash.stem.isdigit():
                if conn.execute(
                    "SELECT 1 FROM ml_imports WHERE id=?", (int(trash.stem),)
                ).fetchone():
                    trash.replace(file(trash.stem))
                else:
                    trash.unlink()

    def source(conn, bid):
        if not conn.execute(
            "SELECT 1 FROM ml_imports WHERE id=? AND error IS NULL", (bid,)
        ).fetchone():
            raise HTTPException(404, "Unknown import")
        if not file(bid).is_file():
            raise HTTPException(409, "Missing local Parquet file")
        return pl.scan_parquet(file(bid))

    def import_data(data, name, preview):
        with lock:
            try:
                meta, x = prepare(data)
            except HTTPException as exc:
                if not preview:
                    with db() as conn:
                        conn.execute(
                            "INSERT INTO ml_imports(name,version,rows,error) VALUES(?,?,0,?)",
                            (name, VERSION, exc.detail),
                        )
                raise
            if preview:
                return {"rows": len(meta), "fields": len(COLUMNS), "version": VERSION}
            model = pipeline()
            try:
                result = model.analyze(x)
            except (ValueError, RuntimeError, pl.exceptions.PolarsError) as exc:
                raise HTTPException(
                    503, "Analysis failed. Check the local ML package before retrying."
                ) from exc
            df = meta.hstack(result).hstack(x)
            stats = summary(df)
            with db() as conn:
                bid = conn.execute(
                    "INSERT INTO ml_imports(name,version,rows,stats) VALUES(?,?,?,?)",
                    (name, VERSION, len(df), json.dumps(stats)),
                ).lastrowid
                path = file(bid)
                with NamedTemporaryFile(
                    dir=folder, suffix=".tmp", delete=False
                ) as stage:
                    tmp = Path(stage.name)
                try:
                    df.write_parquet(tmp, row_group_size=16384)
                    tmp.replace(path)
                    conn.commit()
                except Exception:
                    tmp.unlink(missing_ok=True)
                    path.unlink(missing_ok=True)
                    raise
            return {"id": bid}

    @router.get("/sample")
    def example():
        return Response(sample(), media_type="text/csv")

    @router.post("/imports")
    async def upload(request: Request, preview: bool = False):
        from urllib.parse import unquote

        name = unquote(request.headers.get("x-filename", "flows.csv"))[:180]
        data = bytearray()
        async for block in request.stream():
            if len(data) + len(block) > LIMIT:
                raise HTTPException(413, "Limit 128 MiB per CSV.")
            data.extend(block)
        try:
            return await run_in_threadpool(import_data, bytes(data), name, preview)
        except (sqlite3.Error, OSError, pl.exceptions.ComputeError) as exc:
            raise HTTPException(
                503,
                "Could not save the import. Check free disk space and local storage permissions.",
            ) from exc

    @router.get("/imports")
    def catalog():
        with lock, db() as conn:
            rows = conn.execute("""SELECT i.*, count(r.flow) FILTER(WHERE r.verdict!='') AS closed,
            count(r.flow) FILTER(WHERE r.verdict='') AS drafts,coalesce(sum(r.manual),0) AS manual FROM ml_imports i LEFT JOIN ml_reviews r ON i.id=r.batch GROUP BY i.id ORDER BY i.id DESC""").fetchall()
            return [
                dict(r)
                | {
                    "error": r["error"]
                    or (
                        None
                        if file(r["id"]).is_file()
                        else "Missing local Parquet file. Restore the file and refresh, or import the CSV again."
                    ),
                    "stats": json.loads(r["stats"]) if r["stats"] else None,
                    "bytes": file(r["id"]).stat().st_size
                    if file(r["id"]).exists()
                    else 0,
                }
                for r in rows
            ]

    @router.post("/{bid}/delete")
    def delete(bid: RecordID):
        with lock, db() as conn:
            path = file(bid)
            trash = path.with_suffix(".removed")
            if not conn.execute("DELETE FROM ml_imports WHERE id=?", (bid,)).rowcount:
                raise HTTPException(404, "Unknown import")
            if path.exists():
                try:
                    path.replace(trash)
                except OSError as exc:
                    raise HTTPException(
                        503, "Deletion cancelled. Check local storage permissions."
                    ) from exc
            try:
                conn.commit()
            except Exception:
                if trash.exists():
                    trash.replace(path)
                raise
            try:
                trash.unlink(missing_ok=True)
            except OSError as exc:
                raise HTTPException(
                    503,
                    "Catalog entry removed. Restore storage permissions and restart Vigil to finish file cleanup.",
                ) from exc
            return {"deleted": bid}

    @router.post("/{bid}/flows")
    @router.get("/{bid}/flows")
    def flows(
        bid: RecordID,
        q: str = Body("", max_length=100),
        decision: str = "",
        family: str = "",
        reason: str = "",
        proto: str = "",
        hour: int = -1,
        status: str = "All",
        sort: str = "Newest",
        page: int = Query(0, ge=0, le=500000),
        size: int = Query(100, ge=1, le=200),
    ):
        with lock, db() as conn:
            data = source(conn, bid).select(META)
            reviews = conn.execute(
                "SELECT flow,verdict FROM ml_reviews WHERE batch=?", (bid,)
            ).fetchall()
            if reviews:
                reviewed = pl.DataFrame(
                    [(r[0], "Closed" if r[1] else "Open") for r in reviews],
                    schema={"flow_id": pl.UInt32, "review": pl.String},
                    orient="row",
                )
                data = data.join(reviewed.lazy(), on="flow_id", how="left")
            else:
                data = data.with_columns(pl.lit(None, dtype=pl.String).alias("review"))
            data = data.with_columns(
                pl.coalesce(
                    "review",
                    pl.when(pl.col("decision") == "UNFLAGGED")
                    .then(pl.lit("Unreviewed"))
                    .otherwise(pl.lit("Open")),
                ).alias("review")
            )
            for key, value in [
                ("decision", decision),
                ("family", family),
                ("reason", reason),
                ("review", status if status != "All" else ""),
            ]:
                if value:
                    data = data.filter(pl.col(key) == value)
            if hour >= 0:
                data = data.filter(pl.col("clock") // 3600 == hour)
            if family:
                data = data.filter(pl.col("decision") == "ATTACK_ALERT")
            if proto:
                protocol = pl.col("proto").cast(pl.UInt8)
                if proto == "Other":
                    data = data.filter(~protocol.is_in([1, 6, 17]))
                elif proto.isdecimal() and len(proto) <= 3 and int(proto) <= 255:
                    data = data.filter(protocol == int(proto))
                else:
                    raise HTTPException(422, "Invalid protocol filter.")
            q = q.strip()
            if q.startswith("#"):
                # Match the canonical ID without casting every row to text.
                digits = q[1:]
                if not (
                    digits.isascii()
                    and digits.isdecimal()
                    and not digits.startswith("0")
                    and len(digits) <= len(str(MAX_ROWS))
                ):
                    return {"rows": [], "total": 0, "page": 0}
                data = data.filter(pl.col("flow_id") == int(digits))
            elif q.lower().startswith(("ip:", "port:")):
                field, term = q.split(":", 1)
                term = term.strip()
                if field.lower() == "port":
                    if (
                        not term.isascii()
                        or not term.isdecimal()
                        or len(term) > 5
                        or int(term) > 65535
                    ):
                        raise HTTPException(422, "Enter a port from 0 to 65535.")
                    data = data.filter(
                        pl.any_horizontal(
                            pl.col("sport", "port").cast(pl.UInt16) == int(term)
                        )
                    )
                else:
                    data = data.filter(
                        pl.any_horizontal(
                            pl.col("src", "dst").str.to_lowercase() == term.lower()
                        )
                    )
            elif q:
                data = data.filter(
                    pl.any_horizontal(
                        pl.col("flow_id", "src", "dst", "sport", "port")
                        .cast(pl.String)
                        .str.to_lowercase()
                        .str.contains(q.lower(), literal=True)
                    )
                )
            key = {
                "PCA error": "anomaly_score",
                "Probability": "binary_probability",
            }.get(sort, "clock")
            order = [pl.col(key), pl.col("flow_id")]
            descending = [sort != "Oldest", False]
            if sort == "Open first":
                order.insert(0, pl.col("review") == "Open")
                descending.insert(0, True)
            total = data.select(pl.len()).collect().item()
            page = min(page, max(0, (total - 1) // size))
            rows = (
                data.sort(order, descending=descending)
                .slice(page * size, size)
                .collect()
            )
            return {"rows": rows.to_dicts(), "total": total, "page": page}

    def get_flow(conn, bid, fid):
        df = source(conn, bid).filter(pl.col("flow_id") == fid).collect()
        if not len(df):
            raise HTTPException(404, "Unknown flow")
        return df.row(0, named=True)

    @router.get("/{bid}/flows/{fid}")
    def detail(bid: RecordID, fid: RecordID):
        with lock, db() as conn:
            row = get_flow(conn, bid, fid)
            review = conn.execute(
                "SELECT note,verdict,revision,updated FROM ml_reviews WHERE batch=? AND flow=?",
                (bid, fid),
            ).fetchone()
            if not review or not review["verdict"]:
                row.pop("annotation")
            return {
                "features": list(feature_units()),
                "units": feature_units(),
                "pca_contributions": pca_evidence(row),
                "flow": {
                    k: None if isinstance(v, float) and not math.isfinite(v) else v
                    for k, v in row.items()
                },
                "review": dict(review) if review else None,
            }

    @router.post("/{bid}/flows/{fid}")
    def write(bid: RecordID, fid: RecordID, review: Review):
        if review.verdict and not review.text.strip():
            raise HTTPException(422, "Add a rationale before closing.")
        with lock, db() as conn:
            row = get_flow(conn, bid, fid)
            old = conn.execute(
                "SELECT verdict,revision FROM ml_reviews WHERE batch=? AND flow=?",
                (bid, fid),
            ).fetchone()
            if (old and old[0]) or (old[1] if old else 0) != review.revision:
                raise HTTPException(409, "Review closed or changed. Reload the flow.")
            conn.execute(
                "INSERT OR REPLACE INTO ml_reviews VALUES(?,?,?,?,?,?,CURRENT_TIMESTAMP)",
                (
                    bid,
                    fid,
                    review.text,
                    review.verdict,
                    int(row["decision"] == "UNFLAGGED"),
                    review.revision + 1,
                ),
            )
            return {"revision": review.revision + 1}

    def closed_revision(conn, bid, fid):
        saved = conn.execute(
            "SELECT revision FROM ml_reviews WHERE batch=? AND flow=? AND verdict IN ('Benign','Suspicious','Inconclusive') AND length(trim(note))>0",
            (bid, fid),
        ).fetchone()
        if not saved:
            raise HTTPException(409, "Close the review before requesting assistance.")
        return saved["revision"]

    @router.post("/{bid}/flows/{fid}/advice")
    def assistance(bid: int, fid: int):
        # Never accept evidence, labels, model settings or closure state from the client.
        if not (0 < bid < 2**63 and 0 < fid < 2**63):
            raise HTTPException(404, "Unknown flow")
        with lock, db(read_only=True) as conn:
            frame = source(conn, bid)
            try:
                selected = (
                    frame.filter(pl.col("flow_id") == fid)
                    .select(flow_context.INPUTS)
                    .collect()
                )
                if selected.is_empty():
                    raise HTTPException(404, "Unknown flow")
                revision = closed_revision(conn, bid, fid)
                if selected.height != 1:
                    raise ValueError("Ambiguous flow")
                evidence = flow_context.build(
                    frame, selected.row(0, named=True), pipeline()
                )
            except (
                ValueError,
                TypeError,
                KeyError,
                OSError,
                pl.exceptions.PolarsError,
            ) as exc:
                raise HTTPException(
                    409, "Stored evidence unavailable or incompatible."
                ) from exc

        def recheck():
            with lock, db(read_only=True) as conn:
                source(conn, bid)
                if closed_revision(conn, bid, fid) != revision:
                    raise HTTPException(409, "Review changed. Reload the case.")

        def generate(text, schema):
            recheck()
            return assistant(text, schema)

        # Keep SQLite and the workspace lock out of model calls.
        if assistant is None:
            result = advice.fallback(evidence, ("offline",))
        elif not generating.acquire(blocking=False):
            result = advice.fallback(evidence, ("busy",))
        else:
            try:
                result = advice.review(
                    evidence, generate, closed=True, constrained=True
                )
            finally:
                generating.release()
        recheck()
        return {
            "batch": bid,
            "flow": fid,
            "revision": revision,
            "evidence": evidence.model_dump(),
            "attempts": 0
            if result.reasons in (("offline",), ("busy",), ("no_match",))
            else len(result.reasons) + int(result.mode == "validated_selection"),
            **asdict(result),
        }

    return router
