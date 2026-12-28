"""Closed-case evidence validation for the local assistant."""

import json
from collections.abc import Callable
from dataclasses import dataclass
from http.client import HTTPException
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator


class Strict(BaseModel):
    model_config = ConfigDict(
        strict=True, extra="forbid", frozen=True, allow_inf_nan=False
    )


class Window(Strict):
    exact: int = Field(ge=0)
    src: int = Field(ge=0)
    dst: int = Field(ge=0)
    unique: int = Field(ge=0)
    partial: bool

    @model_validator(mode="after")
    def union(self):
        if (
            not max(self.src, self.dst)
            <= self.unique
            <= self.src + self.dst - self.exact
        ):
            raise ValueError("Inconsistent group counts")
        return self


class Packets(Strict):
    observed: int = Field(ge=0)
    benign_p95: float = Field(ge=0)


class Detector(Strict):
    queue: Literal["Anomaly review"]
    pca_error: float = Field(ge=0)
    threshold: float = Field(ge=0)


WINDOWS = ("w60", "w300", "w900")


class Evidence(Strict):
    w60: Window
    w300: Window
    w900: Window
    packets: Packets
    detector: Detector

    @model_validator(mode="after")
    def nested(self):
        for a, b in [(self.w60, self.w300), (self.w300, self.w900)]:
            if a.partial and not b.partial:
                raise ValueError("Inconsistent history coverage")
            # Disjoint increments must also describe a feasible union.
            Window(
                **{
                    k: getattr(b, k) - getattr(a, k)
                    for k in ("src", "dst", "unique", "exact")
                },
                partial=b.partial,
            )
        return self

    @property
    def incomplete(self):
        return tuple(k for k in WINDOWS if getattr(self, k).partial)

    def facts(self):
        lines = []
        for key in WINDOWS:
            w = getattr(self, key)
            coverage = "incomplete" if w.partial else "complete"
            lines.append(
                f"{key} ({coverage}): exact={w.exact} flows, src={w.src} flows, dst={w.dst} flows, union={w.unique} flows"
            )
        lines.append(
            f"packets.observed={self.packets.observed} packets, benign P95={self.packets.benign_p95:g} packets"
        )
        lines.append(
            f"{self.detector.queue}: PCA error {self.detector.pca_error}, threshold {self.detector.threshold}"
        )
        return "\n".join(lines)


class Claim(Strict):
    source: Literal[
        "w60.exact",
        "w60.src",
        "w60.dst",
        "w300.exact",
        "w900.exact",
        "packets.observed",
    ]
    value: int = Field(ge=0)
    unit: Literal["flows", "packets"]
    hypothesis: Literal[
        "polling", "client_jobs", "service_demand", "transfer", "capture_gap"
    ]
    check: Literal[
        "schedule", "processes", "service_logs", "transfer_logs", "capture_logs"
    ]


@dataclass(frozen=True)
class Guidance:
    check: str
    hypothesis: str
    missing: str
    action: str


GUIDES = {
    "polling": Guidance(
        "schedule",
        "Matching connections repeated. A scheduled task or a burst of retries could explain them.",
        "Counts alone cannot show timing or connection outcomes.",
        "Compare connection times and outcomes in host logs. Look for regular intervals or rapid retries after failures.",
    ),
    "client_jobs": Guidance(
        "processes",
        "More flows share the source than the destination. One process may have opened several connections.",
        "The counts do not identify the process or the number of distinct peers.",
        "Match the source host’s connection logs to process IDs in the preceding minute. Check whether one process accounts for the activity.",
    ),
    "service_demand": Guidance(
        "service_logs",
        "More flows share the destination than the source. Requests may be concentrated on one service.",
        "These counts do not identify distinct clients or confirm a service request.",
        "Group destination logs by service and response status for the preceding minute. Check whether one service accounts for the activity.",
    ),
    "transfer": Guidance(
        "transfer_logs",
        "The packet count exceeds the benign P95. A data transfer is one possible explanation.",
        "Packet count alone does not establish the volume or purpose of a transfer.",
        "Compare application transfer logs with this flow’s time and byte count. Check for a matching transfer before attributing the packet count.",
    ),
    "capture_gap": Guidance(
        "capture_logs",
        "The window starts before the observed capture history. Earlier activity may be missing.",
        "Coverage before the first recorded flow is unknown.",
        "Compare the collector start time and any recorded gaps with this window before interpreting low counts.",
    ),
}
FEEDBACK = {
    "schema": "Return only one object with the required fields and types.",
    "evidence": "Use a listed field from the supplied evidence.",
    "numeric": "Copy the integer at the selected source exactly. Do not combine counts.",
    "semantic": "Match the field, unit, hypothesis and check. Zero does not mean missing.",
    "policy": "Use only the allowed hypothesis and defensive check IDs. No verdict or prose.",
    "runtime": "The runtime did not return a complete response.",
}


class Rejected(ValueError):
    pass


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise Rejected("schema")
        result[key] = value
    return result


def supported(e: Evidence):
    pairs = []
    for key in WINDOWS:
        w = getattr(e, key)
        if w.partial:
            pairs.append((key + ".exact", "capture_gap"))
        if w.exact >= 2:
            pairs.append((key + ".exact", "polling"))
    if e.w60.src > e.w60.dst:
        pairs.append(("w60.src", "client_jobs"))
    if e.w60.dst > e.w60.src:
        pairs.append(("w60.dst", "service_demand"))
    if e.packets.observed > e.packets.benign_p95:
        pairs.append(("packets.observed", "transfer"))
    return pairs


def retry_schema(e: Evidence):
    schema = Claim.model_json_schema()
    pairs = supported(e)
    if pairs:
        # Constrain each field independently. Validate the complete tuple again.
        for field, choices in {
            "source": [s for s, h in pairs],
            "hypothesis": [h for s, h in pairs],
            "check": [GUIDES[h].check for s, h in pairs],
        }.items():
            schema["properties"][field]["enum"] = list(dict.fromkeys(choices))
    return schema


def candidates(e: Evidence):
    """Build complete options from measurements, never from generated prose."""
    choices = []
    for source, hypothesis in supported(e):
        group, field = source.split(".")
        choices.append(
            Claim(
                source=source,
                value=getattr(getattr(e, group), field),
                unit="packets" if group == "packets" else "flows",
                hypothesis=hypothesis,
                check=GUIDES[hypothesis].check,
            )
        )
    return choices


def investigation_choices(e: Evidence):
    """Prioritize checks for review only. Detection and raw eligibility stay fixed."""
    options = candidates(e)
    high, low = sorted((e.w60.src, e.w60.dst), reverse=True)
    directional = high - low >= 2 and high >= 2 * low
    transfer = e.packets.observed > e.packets.benign_p95
    selected = {}
    for row in options:
        if row.hypothesis in ("client_jobs", "service_demand"):
            if not directional or transfer:
                continue
        elif row.hypothesis == "capture_gap" and transfer:
            # Coverage is always disclosed. Current packet counts stand alone.
            continue
        elif row.hypothesis == "polling":
            if getattr(e, row.source.split(".")[0]).partial:
                continue
            if row.source == "w900.exact" and (directional or transfer):
                continue
        # Windows are nested and ordered shortest first. Avoid duplicate advice.
        selected.setdefault(row.hypothesis, row)
    return list(selected.values())


def selection_request(facts, choices, reason=None):
    """Narrow individual fields, but always revalidate the whole returned claim."""
    if not choices:
        raise ValueError("No eligible lead")
    schema = Claim.model_json_schema()
    for field in Claim.model_fields:
        values = list(dict.fromkeys(getattr(option, field) for option in choices))
        schema["properties"][field]["enum"] = values
    options = "\n".join(option.model_dump_json() for option in choices)
    retry = "\nCorrection: " + FEEDBACK[reason] if reason else ""
    return (
        f"""<|im_start|>system
Select one eligible investigation check. Return one complete JSON row exactly as listed. Never mix rows or give a verdict. Prefer direct observations over speculation. When coverage is incomplete consider capture validation. Prefer shorter windows for the same pattern. Counts overlap. Exact matches share source, destination, destination port and protocol. A count alone cannot prove intent or a schedule.{retry}<|im_end|>
<|im_start|>user
{facts}
Eligible rows:
{options}<|im_end|>
<|im_start|>assistant
""",
        schema,
    )


def validate(raw: str, e: Evidence):
    if not isinstance(raw, str) or len(raw) > 4096:
        raise Rejected("schema")
    try:
        data = json.loads(raw, object_pairs_hook=unique_object)
    except (json.JSONDecodeError, RecursionError):
        raise Rejected("schema") from None
    if not isinstance(data, dict):
        raise Rejected("schema")
    if set(data) & {"verdict", "observation", "annotation", "command", "label"}:
        raise Rejected("policy")
    try:
        claim = Claim.model_validate(data)
    except ValidationError as error:
        fields = {x["loc"][0] for x in error.errors() if x["loc"]}
        if "source" in fields:
            raise Rejected("evidence") from None
        if fields & {"hypothesis", "check"} and set(data) == set(Claim.model_fields):
            raise Rejected("policy") from None
        raise Rejected("schema") from None
    group, field = claim.source.split(".")
    if claim.value != getattr(getattr(e, group), field):
        raise Rejected("numeric")
    expected_unit = "packets" if group == "packets" else "flows"
    guide = GUIDES[claim.hypothesis]
    if (
        claim.unit != expected_unit
        or (claim.source, claim.hypothesis) not in supported(e)
        or guide.check != claim.check
    ):
        raise Rejected("semantic")
    return claim


def instructions(e: Evidence, reason: str | None = None):
    retry = "\nCorrection: " + FEEDBACK[reason] if reason else ""
    return f"""<|im_start|>system
Choose one supported investigation lead. Never issue a verdict. Return JSON source, value, unit, hypothesis, check. Copy the exact value of the source field. All window counts are flows, not packets. exact counts matching source, destination, destination port and protocol. src and dst are overlapping groups, not identities. No arithmetic. Select the most relevant applicable rule:
Incomplete window: cite its exact flow count, capture_gap + capture_logs.
At least two exact matches in a window: cite that window's exact flow count, polling + schedule.
If w60.src exceeds w60.dst: w60.src flows, client_jobs + processes.
If w60.dst exceeds w60.src: w60.dst flows, service_demand + service_logs.
If packets.observed exceeds benign P95: packets.observed packets, transfer + transfer_logs.
Example for 8 exact flows in a complete minute: {{"source":"w60.exact","value":8,"unit":"flows","hypothesis":"polling","check":"schedule"}}.
Example for 51 packets above P95: {{"source":"packets.observed","value":51,"unit":"packets","hypothesis":"transfer","check":"transfer_logs"}}.{retry}<|im_end|>
<|im_start|>user
{e.facts()}<|im_end|>
<|im_start|>assistant
"""


@dataclass(frozen=True)
class Result:
    mode: Literal["validated_selection", "backend_only"]
    observation: str
    missing: str
    reasons: tuple[str, ...]
    sources: tuple[str, ...] = ()
    hypothesis: str | None = None
    check: str | None = None


def review(
    e: Evidence,
    generate: Callable[[str, dict], str],
    *,
    closed: bool,
    guided: bool = True,
    constrained: bool = False,
    prioritize: bool = True,
):
    if closed is not True:
        raise PermissionError("Close the review first")
    if not isinstance(e, Evidence):
        raise TypeError("Validated evidence required")
    warning = coverage_warning(e)
    choices = None
    if constrained:
        choices = investigation_choices(e) if prioritize else candidates(e)
    if choices == []:
        return fallback(e, ("no_match",))
    reasons = []
    for attempt in range(2):
        reason = reasons[-1] if reasons else None
        if choices:
            text, schema = selection_request(e.facts(), choices, reason)
        else:
            # Historical controls for the Phase 3.5 and 3.9 comparisons.
            text = instructions(e, reason)
            schema = Claim.model_json_schema()
            if attempt and guided:
                options = [f"{s} -> {h} + {GUIDES[h].check}" for s, h in supported(e)]
                text = text.replace(
                    e.facts(),
                    e.facts()
                    + "\nEligible evidence, hypothesis and check combinations: "
                    + json.dumps(options),
                )
                schema = retry_schema(e)
        try:
            raw = generate(text, schema)
            claim = validate(raw, e)
            if choices is not None and claim not in choices:
                raise Rejected("semantic")
        except Rejected as exc:
            reasons.append(str(exc))
            continue
        except (OSError, HTTPException, RuntimeError, ValueError):
            reasons.append("runtime")
            continue
        guide = GUIDES[claim.hypothesis]
        sources = [claim.source]
        if claim.hypothesis == "transfer":
            sources.append("packets.benign_p95")
        if claim.hypothesis in ("client_jobs", "service_demand"):
            sources.append("w60.dst" if claim.source == "w60.src" else "w60.src")
        if claim.hypothesis == "capture_gap":
            sources.append(claim.source.split(".")[0] + ".partial")
        return Result(
            "validated_selection",
            e.facts(),
            warning + guide.missing,
            tuple(reasons),
            tuple(sources),
            guide.hypothesis,
            guide.action,
        )
    return fallback(e, tuple(reasons))


def coverage_warning(e: Evidence):
    return (
        "Incomplete history: " + ", ".join(e.incomplete) + ". " if e.incomplete else ""
    )


def fallback(e: Evidence, reasons: tuple[str, ...]):
    return Result(
        "backend_only",
        e.facts(),
        coverage_warning(e)
        + (
            "No supported hypothesis for this evidence. Review the measurements manually."
            if reasons == ("no_match",)
            else "AI assistance unavailable. Review the measured evidence manually."
        ),
        reasons,
    )
