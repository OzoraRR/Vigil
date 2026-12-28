"""Compare suggested first checks with a scenario rubric on closed local cases."""

import argparse
import json
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.ai_quality import cases
from scripts.assisted_workbench import local_assistant
from scripts.validation_study import scenarios
from vigil import advice as a

# Analyst walkthrough priorities, not attack labels. Multiple defensible checks
# can share a row. Codes identify the first log source to examine.
CODES = {
    "polling": "R",
    "client_jobs": "C",
    "service_demand": "S",
    "transfer": "T",
    "capture_gap": "G",
}
RUBRIC = {
    "replay": [
        "N",
        "R",
        "R",
        "C",
        "R",
        "R",
        "R",
        "C",
        "C",
        "S",
        "C",
        "C",
        "T",
        "N",
        "N",
    ],
    "additional": [
        "R",
        "R",
        "R",
        "R",
        "R",
        "R",
        "N",
        "C",
        "RC",
        "R",
        "RS",
        "S",
        "T",
        "S",
        "N",
    ],
}
PROBES = {
    "burst": "RT",
    "sustained": "R",
    "partial": "G",
    "source": "C",
    "destination": "S",
    "quiet": "T",
    "overlap_corrected": "R",
    "limited": "T",
    "equal_p95": "N",
    "single_repeat": "N",
    "partial_zero": "G",
    "later_matches": "R",
}


def evaluate(e, generate, *, previous):
    options = a.candidates(e) if previous else a.investigation_choices(e)
    calls = 0

    def invoke(text, schema):
        nonlocal calls
        calls += 1
        return generate(text, schema)

    r = a.review(e, invoke, closed=True, constrained=True, prioritize=not previous)
    assert calls <= 2 and "runtime" not in r.reasons
    if r.mode == "backend_only":
        assert not options and calls == 0 and r.reasons == ("no_match",)
        assert not r.sources and r.check is r.hypothesis is None
        return "N", calls
    match = [
        row
        for row in options
        if row.source == r.sources[0] and a.GUIDES[row.hypothesis].action == r.check
    ]
    assert (
        len(match) == 1
        and r.missing
        and r.hypothesis == a.GUIDES[match[0].hypothesis].hypothesis
    )
    assert bool(e.incomplete) == ("Incomplete history" in r.missing)
    return CODES[match[0].hypothesis], calls


def score(expected, observed):
    return sum(
        code in allowed for allowed, code in zip(expected, observed, strict=True)
    )


def run(generate, data, previous):
    report = {}
    for group in [*RUBRIC, "synthetic"]:
        if group == "synthetic":
            fixtures = dict(scenarios())
            rows = [fixtures[name] for name in PROBES]
            expected = list(PROBES.values())
        else:
            rows = [e for name, e, w in data if name == group]
            expected = RUBRIC[group]
        choices = [
            a.candidates(e) if previous else a.investigation_choices(e) for e in rows
        ]
        checks = [{CODES[c.hypothesis] for c in cs} for cs in choices]
        observed = []
        calls = 0
        for e in rows:
            code, n = evaluate(e, generate, previous=previous)
            calls += n
            observed.append(code)
        report[group] = {
            "cases": len(rows),
            "calls": calls,
            "multiple_rows": sum(len(cs) > 1 for cs in choices),
            "distinct_alternatives": sum(len(cs) > 1 for cs in checks),
            "selections": observed,
            "counts": dict(Counter(observed)),
            "matches": score(expected, observed),
        }
        print(group, report[group], flush=True)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--previous", action="store_true")
    args = parser.parse_args()
    with TemporaryDirectory() as tmp, local_assistant() as gen:
        result = run(gen, list(cases(Path(tmp))), args.previous)
    name = "previous" if args.previous else "current"
    Path(f"docs/ai_acceptance_{name}.json").write_text(
        json.dumps(result, indent=2) + "\n"
    )
