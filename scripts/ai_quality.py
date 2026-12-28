"""Local validation-only comparison. Retain aggregate metrics, never raw generations."""

import json
import random
import time
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import polars as pl

from scripts.assistance_e2e import serve, snapshot
from scripts.assisted_workbench import local_assistant
from scripts.validation_study import scenarios
from vigil import advice as a
from vigil.benchmark import export_validation
from vigil.flow_context import FlowEvidence


def cases(folder):
    path = folder / "quality.sqlite"
    csv = folder / "validation.csv"
    export_validation(csv)
    store = folder / "quality-flows/1.parquet"
    with serve(path) as call:
        assert call("POST", "imports", csv.read_bytes())["id"] == 1
        frame = pl.read_parquet(
            store, columns=["flow_id", "reason", "src", "dst", "port", "proto", "clock"]
        )
        assert frame.height == 425311
        sets = {"replay": [], "additional": []}
        rng = random.Random(390)
        for reason in sorted(frame["reason"].unique()):
            ids = frame.filter(pl.col("reason") == reason)["flow_id"].to_list()
            replay = [ids[0], ids[len(ids) // 2], ids[-1]]
            sets["replay"].extend(replay)
            sets["additional"].extend(
                rng.sample([i for i in ids if i not in replay], 3)
            )
        assert len(set(sets["replay"] + sets["additional"])) == 30
        for ids in sets.values():
            for fid in ids:
                call(
                    "POST",
                    f"1/flows/{fid}",
                    {"text": "PRIVATE_NOTE", "revision": 0, "verdict": "Inconclusive"},
                )
        before = snapshot(path), snapshot(store)
        for group, ids in sets.items():
            for fid in ids:
                result = call("POST", f"1/flows/{fid}/advice")
                e = FlowEvidence.model_validate(result["evidence"])
                row = frame.row(fid - 1, named=True)
                assert row["flow_id"] == fid
                yield group, e, hour(frame, row)
        assert before == (snapshot(path), snapshot(store))


def hour(frame, row):
    clock = pl.col("clock")
    t = row["clock"]
    history = frame.filter((clock >= t - 3600) & (clock < t))
    src = pl.col("src") == row["src"]
    dst = pl.col("dst") == row["dst"]
    exact = (
        src & dst & (pl.col("port") == row["port"]) & (pl.col("proto") == row["proto"])
    )
    start = frame.filter(clock >= t // 86400 * 86400)["clock"].min()
    return a.Window(
        **history.select(
            **{
                name: expr.sum()
                for name, expr in {
                    "exact": exact,
                    "src": src,
                    "dst": dst,
                    "unique": src | dst,
                }.items()
            }
        ).row(0, named=True),
        partial=t - start < 3600,
    )


def diagnose(e, raw):
    try:
        a.validate(raw, e)
        return "valid"
    except a.Rejected as ex:
        if str(ex) != "semantic":
            return str(ex)
    c = a.Claim.model_validate_json(raw)
    if c.unit != ("packets" if c.source == "packets.observed" else "flows"):
        return "unit"
    if (
        c.source == "packets.observed"
        and c.hypothesis == "transfer"
        and c.value <= e.packets.benign_p95
    ):
        return "transfer_at_or_below_p95"
    if (c.source, c.hypothesis) not in a.supported(e):
        return (
            c.source
            + " / "
            + c.hypothesis
            + (" / zero" if not c.value else " / positive")
        )
    return "check"


def measure(e, generate, *, optimized):
    outputs = []

    def call(text, schema):
        raw = generate(text, schema)
        outputs.append(diagnose(e, raw))
        return raw

    start = time.perf_counter()
    result = a.review(e, call, closed=True, constrained=optimized, prioritize=False)
    assert len(outputs) <= 2 and "runtime" not in result.reasons
    lead = next(
        (
            key
            for key, guide in a.GUIDES.items()
            if result.hypothesis == guide.hypothesis
        ),
        None,
    )
    return {
        "errors": outputs,
        "seconds": round(time.perf_counter() - start, 3),
        "eligible": len(a.supported(e)),
        "mode": result.mode,
        "lead": lead if optimized else None,
    }


def extended(e, w, generate):
    """Offline D43 comparison. Keep the extra field outside the live contract."""
    from typing import Literal

    class Extra(a.Claim):
        source: Literal["w3600.exact"]

    choices = a.candidates(e)
    for enabled, hypothesis in [(w.partial, "capture_gap"), (w.exact >= 2, "polling")]:
        if enabled:
            choices.append(
                Extra(
                    source="w3600.exact",
                    value=w.exact,
                    unit="flows",
                    hypothesis=hypothesis,
                    check=a.GUIDES[hypothesis].check,
                )
            )
    coverage = "incomplete" if w.partial else "complete"
    facts = (
        e.facts()
        + f"\nw3600 ({coverage}): exact={w.exact} flows, src={w.src} flows, dst={w.dst} flows, union={w.unique} flows"
    )
    errors = []
    lead = None
    selected_hour = False
    start = time.perf_counter()
    for _ in range(2):
        if not choices:
            break
        raw = generate(
            *a.selection_request(facts, choices, errors[-1] if errors else None)
        )
        try:
            if not isinstance(raw, str) or len(raw) > 4096:
                raise a.Rejected("schema")
            data = json.loads(raw, object_pairs_hook=a.unique_object)
            if isinstance(data, dict) and data.get("source") == "w3600.exact":
                claim = Extra.model_validate(data)
                if claim not in choices:
                    raise a.Rejected("semantic")
                selected_hour = True
            else:
                claim = a.validate(raw, e)
        except a.Rejected as exc:
            errors.append(str(exc))
        except (ValueError, RecursionError):
            errors.append("schema")
        else:
            errors.append("valid")
            lead = claim.hypothesis
            break
    return {
        "errors": errors,
        "seconds": round(time.perf_counter() - start, 3),
        "eligible": len(choices),
        "mode": "validated_selection" if lead else "backend_only",
        "lead": lead,
        "hour": selected_hour,
    }


def summary(rows):
    from statistics import median

    first = Counter(r["errors"][0] if r["errors"] else "skipped" for r in rows)
    return {
        "cases": len(rows),
        "eligible": sum(bool(r["eligible"]) for r in rows),
        "multiple": sum(r["eligible"] > 1 for r in rows),
        "first": dict(first),
        "accepted": sum(r["mode"] == "validated_selection" for r in rows),
        "calls": sum(len(r["errors"]) for r in rows),
        "median_seconds": round(median(r["seconds"] for r in rows), 3),
        "selected_hour": sum(r.get("hour", False) for r in rows),
        "leads": dict(Counter(r["lead"] for r in rows if r.get("lead"))),
    }


def ablate(e, generate):
    """Change only the worked transfer example in the historical first prompt."""
    original = a.instructions(e)
    line = next(
        line
        for line in original.splitlines()
        if line.startswith("Example for 51 packets")
    )
    text = original.replace("\n" + line.split("<|im_end|>")[0], "")
    assert text.count("<|im_end|>") == 2 and "Example for 51" not in text
    return diagnose(e, generate(text, a.Claim.model_json_schema()))


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--arm", choices=["baseline", "paired", "ablation", "synthetic"], required=True
    )
    arm = parser.parse_args().arm
    with TemporaryDirectory() as tmp, local_assistant() as gen:
        if arm == "synthetic":
            for name, e in scenarios():
                if e:
                    r = measure(e, gen, optimized=True)
                    print(name, r["lead"], r["errors"], flush=True)
        else:
            data = list(cases(Path(tmp)))
            if arm == "ablation":
                print(
                    Counter(ablate(e, gen) for group, e, w in data if group == "replay")
                )
            else:
                results = {}
                rng = random.Random(39)
                if arm == "paired":
                    data.reverse()
                for group, e, w in data:
                    arms = ["baseline"] if arm == "baseline" else ["optimized", "hour"]
                    rng.shuffle(arms)
                    for variant in arms:
                        if variant == "hour":
                            r = extended(e, w, gen)
                        else:
                            r = measure(e, gen, optimized=variant == "optimized")
                        results.setdefault(group + "_" + variant, []).append(r)
                print(json.dumps({k: summary(v) for k, v in results.items()}, indent=2))
