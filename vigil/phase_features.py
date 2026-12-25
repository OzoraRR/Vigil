"""Phase 1.4. Offline feature contract for CICIDS-2017 development folds."""

import ipaddress
import json
import os
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import polars as pl

from vigil.experiment import SETS, features
from vigil.partition import NAMES, ROOT, digest, fit_rows
from vigil.review import verify_source
from vigil.scope import require_scoped

DIR = ROOT / "features_v1"
SPLIT = ROOT / "split_v1"
FLOWS = SETS["D"]
PROTOCOL = ["tcp", "udp", "icmp", "other"]
PORTS = {
    "web": [80, 443, 8080, 8443],
    "remote": [22, 23, 3389],
    "transfer": [20, 21, 69],
    "mail": [25, 110, 143, 465, 587, 993, 995],
    "database": [3306, 5432, 1433, 27017],
    "dns": [53],
    "sharing": [139, 445, 2049],
    "management": [161, 162],
    "time": [123],
}
SERVICES = list(PORTS) + ["other", "ambiguous", "na"]
DIRECTIONS = ["request", "response", "ambiguous", "unknown", "na"]
SCOPES = ["private", "global", "special"]
BANDS = ["system", "user", "dynamic", "na"]
CONTEXT = [
    "source_starts",
    "source_hosts",
    "source_ports",
    "dest_starts",
    "dest_sources",
    "pair_starts",
    "pair_ports",
    "service_starts",
    "host_diversity",
    "port_diversity",
]
WINDOWS = (1, 5, 10)
ENDPOINTS = [
    prefix + name
    for prefix, group in [
        ("proto_", PROTOCOL),
        ("svc_", SERVICES),
        ("dir_", DIRECTIONS),
        ("band_", BANDS),
        ("src_scope_", SCOPES),
        ("dst_scope_", SCOPES),
    ]
    for name in group
]


def encoded(values, labels, prefix):
    return pl.DataFrame(
        {prefix + k: (values == i).astype(np.uint8) for i, k in enumerate(labels)}
    )


def endpoint_features(df):
    proto, sp, dp = (df[k].to_numpy() for k in ("proto", "sport", "port"))
    tcp, udp = proto == 6, proto == 17
    applicable = tcp | udp
    p = np.select([tcp, udp, proto == 1], [0, 1, 2], default=3)
    lut = np.full((2, 65536), -1, dtype=np.int16)
    for i, ports in enumerate(PORTS.values()):
        for port in ports:
            if port not in (69, 161, 162, 123):
                lut[0, port] = i
            if port in (53, 443, 3389, 69, 123, 161, 162, 2049):
                lut[1, port] = i
    a, b = lut[udp.astype(int), sp], lut[udp.astype(int), dp]
    both = (a >= 0) & (b >= 0)
    category = np.select(
        [~applicable, both & (a != b), b >= 0, a >= 0],
        [len(PORTS) + 2, len(PORTS) + 1, b, a],
        default=len(PORTS),
    )
    direction = np.select([~applicable, both, b >= 0, a >= 0], [4, 2, 0, 1], default=3)
    band = np.select([~applicable, sp < 1024, sp < 49152], [3, 0, 1], default=2)
    parts = [
        encoded(p, PROTOCOL, "proto_"),
        encoded(category, SERVICES, "svc_"),
        encoded(direction, DIRECTIONS, "dir_"),
        encoded(band, BANDS, "band_"),
    ]
    private = [
        ipaddress.ip_network(n)
        for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
    ]

    def scope(x):
        ip = ipaddress.ip_address(x)
        if any(ip in net for net in private):
            return 0
        return 1 if ip.is_global and not ip.is_multicast else 2

    for k in ("src", "dst"):
        mapping = {v: scope(v) for v in df[k].unique()}
        parts.append(
            encoded(
                df[k].replace_strict(mapping, return_dtype=pl.UInt8).to_numpy(),
                SCOPES,
                k + "_scope_",
            )
        )
    return pl.concat(parts, how="horizontal")


def history(df):
    """Compute exact distinct counts in prior complete minutes, isolated by day and fold."""
    out = {w: {} for w in WINDOWS}
    for keys, name, distinct in [
        (["src"], "source", {"dst": "source_hosts", "port": "source_ports"}),
        (["dst"], "dest", {"src": "dest_sources"}),
        (["src", "dst"], "pair", {"port": "pair_ports"}),
        (["dst", "port"], "service", {}),
    ]:
        group = (
            df.select(pl.struct(["fold", "day", *keys]).rank("dense"))
            .to_series()
            .to_numpy()
            .astype(np.int64)
        )
        clock = group * 1500 + df["start"].to_numpy() % 86400 // 60
        order = np.argsort(clock, kind="stable")
        t = clock[order]
        unique, inv = np.unique(t, return_inverse=True)
        right = t.searchsorted(unique)

        def restore(v, t=t, order=order, inv=inv):
            result = np.empty(len(t), dtype=np.float32)
            result[order] = v[inv]
            return result

        for w in WINDOWS:
            out[w][name + "_starts"] = restore(right - t.searchsorted(unique - w))
        for key, field in distinct.items():
            v = df[key].to_numpy()[order]
            ix = np.lexsort((t, v, group[order]))
            same = (np.diff(group[order][ix]) == 0) & (v[ix[1:]] == v[ix[:-1]])
            # A prior start represents its distinct value until expiry or replacement.
            expiry = np.full(len(t), np.iinfo(np.int64).max)
            expiry[ix[:-1][same]] = t[ix[1:][same]]
            for w in WINDOWS:
                expired = np.sort(np.minimum(t + w, expiry)).searchsorted(unique)
                out[w][field] = restore(right - expired)
    for row in out.values():
        denom = np.maximum(row["source_starts"], 1)
        row["host_diversity"] = row["source_hosts"] / denom
        row["port_diversity"] = row["source_ports"] / denom
    return pl.DataFrame(
        {f"{k}_{w}m": row[k] for w, row in out.items() for k in CONTEXT}
    )


def metadata(archive):
    pieces = []
    with ZipFile(archive) as z:
        for member in sorted(z.namelist()):
            if not member.endswith(".csv"):
                continue
            raw = z.read(member)
            if "WebAttacks" in member:
                raw = raw.decode("cp1252").encode()
            header = [s.strip() for s in raw[:4096].splitlines()[0].decode().split(",")]
            if header[1:6] != [
                "Source IP",
                "Source Port",
                "Destination IP",
                "Destination Port",
                "Protocol",
            ]:
                raise ValueError("Unexpected CIC schema")
            d = pl.read_csv(
                raw,
                has_header=False,
                skip_rows=1,
                columns=[1, 2, 3, 4, 5],
                infer_schema=False,
            )
            d.columns = ["src", "sport", "dst", "port", "proto"]
            pieces.append(
                d.with_row_index("record", offset=2).with_columns(
                    pl.lit(Path(member).name).alias("source"),
                    pl.col("record").cast(pl.Int64),
                    pl.col("src", "dst").str.strip_chars(),
                    pl.col("sport", "port", "proto").str.strip_chars().cast(pl.UInt16),
                )
            )
    return pl.concat(pieces)


def partition_tables(names):
    archive = Path(
        os.environ.get(
            "VIGIL_CSV_ZIP", Path.home() / "Downloads/GeneratedLabelledFlows.zip"
        )
    )
    verify_source(archive, ROOT)
    manifest = json.loads((SPLIT / "manifest.json").read_text())
    if manifest["archive_sha256"] != (ROOT / "source.sha256").read_text().strip():
        raise ValueError("Archive mismatch")
    DIR.mkdir(parents=True, exist_ok=True)
    meta = metadata(archive)
    for name in names:
        fold = NAMES.index(name)
        path = SPLIT / f"{name}.parquet"
        if digest(path) != manifest["partitions"][name]["sha256"]:
            raise ValueError("Split changed")
        d = pl.read_parquet(path)
        require_scoped(d)
        if d["fold"].unique().to_list() != [fold]:
            raise ValueError("Wrong fold")
        ids = d.select(
            "source",
            "record",
            "start",
            "fold",
            "day",
            "binary",
            "family",
            "group",
            "label",
        )
        x = features(d).cast(pl.Float32)
        del d
        events = ids.join(
            meta,
            on=["source", "record"],
            how="left",
            maintain_order="left",
            validate="1:1",
        )
        if sum(
            events.select("src", "dst", "sport", "port", "proto").null_count().row(0)
        ):
            raise ValueError("Missing metadata")
        x = x.hstack(endpoint_features(events)).hstack(
            ids.select("family", "binary", "label", "group", "fold")
        )
        events = events.with_columns(pl.col("src", "dst").hash(seed=42))
        for pure in [False, True] if fold < 2 else [False]:
            if pure:
                events = fit_rows(events, "anomaly")
                x = fit_rows(x, "anomaly")
            z = x.hstack(history(events))
            yield name, pure, z
            del z


def build():
    for name, pure, z in partition_tables(NAMES[:3]):
        file = DIR / f"{name}{'_pure' if pure else ''}.parquet"
        z.write_parquet(file)
        print(file, z.shape, flush=True)
        del z
    (DIR / "split.sha256").write_text(digest(SPLIT / "manifest.json"))


if __name__ == "__main__":
    build()
