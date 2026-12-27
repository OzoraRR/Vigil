"""Paired synthetic prompt comparison. No live data, labels or application writes."""

import hashlib
import json
import os
import random
import tempfile
import time
from pathlib import Path

from pydantic import ValidationError

from scripts.local_llm import QWEN, Advice, evidence, prompt, request, server

# exact, source, destination, union. New cases are not used in demonstrations.
NEW = {
    "source": (9, [(0, 57, 2, 59), (0, 64, 5, 69), (1, 88, 14, 99)]),
    "destination": (7, [(0, 1, 93, 94), (1, 6, 153, 157), (1, 12, 201, 210)]),
    "quiet": (850, [(0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0)]),
    "overlap": (13, [(12, 14, 15, 16), (18, 23, 25, 28), (29, 34, 36, 40)]),
    "limited": (88, [(4, 7, 8, 10), (4, 7, 8, 10), (4, 7, 8, 10)]),
}
CASES = ["burst", "sustained", "partial", *NEW]
ARMS = ["control", "A", "B", "C", "D", "E"]
WINDOWS = ["w60", "w300", "w900"]
RULES = """You support a network analyst. Separate observations from uncertain explanations. Never infer intent, label traffic, invent missing evidence, or claim authentication outcomes. A high anomaly score alone cannot prove an attack. Respect each unit. Describe a plausible explanation cautiously, identify a specific evidence gap, and propose one concrete defensive log or host check. If any history is partial, say 'incomplete history' in missing. Cite only top-level keys supporting your claims."""
GLOSSARY = """Units: w60, w300, w900 describe nested preceding time windows in seconds excluding the current flow. All their counts are FLOWS. exact counts prior flows with identical source IP, destination IP, destination port and protocol. src and dst count prior flows sharing that endpoint, not distinct hosts. unique counts their union in flows. Do not sum groups or windows. partial=true means history is incomplete. packets.observed counts packets inside the current flow only. benign_p95 is a reference packet count. detector.pca_error and threshold are unitless anomaly measurements, not probabilities."""
EXAMPLES = [
    (
        "w60 exact=8, src=11, dst=10, unique=13, partial=false, packets.observed=33",
        "Scheduled polling could explain repeated matches.",
        "Host role is unknown.",
        "Compare the timing with the host job schedule.",
    ),
    (
        "w60 exact=2, src=4, dst=5, unique=6, partial=true, packets.observed=19",
        "A periodic health check could explain a few repeats.",
        "Incomplete history limits comparison.",
        "Inspect capture continuity and service logs.",
    ),
]


def case_data(case):
    if case not in NEW:
        return evidence(case)
    packets, counts = NEW[case]
    data = evidence("burst")
    data["packets"]["observed"] = packets
    for key, values in zip(WINDOWS, counts, strict=True):
        data[key] = dict(
            zip(("exact", "src", "dst", "unique"), values, strict=True)
        ) | {"partial": case == "limited"}
    return data


def facts(data):
    lines = []
    for key in WINDOWS:
        w = data[key]
        lines.append(
            f"{key} exact={w['exact']} flows, src={w['src']} flows, dst={w['dst']} flows, union={w['unique']} flows"
            + (" (incomplete history)" if w["partial"] else "")
        )
    p = data["packets"]
    lines.append(
        f"packets: selected flow {p['observed']} packets, benign P95 {p['benign_p95']} packets"
    )
    d = data["detector"]
    lines.append(
        f"detector: {d['queue']}, PCA error {d['pca_error']}, threshold {d['threshold']}"
    )
    return "\n".join(lines)


def make_input(case, arm):
    data = case_data(case)
    base = prompt("burst", CASES.index(case) + 1).replace(
        json.dumps(evidence("burst"), separators=(",", ":")),
        json.dumps(data, separators=(",", ":")),
    )
    if arm == "control":
        return base, Advice.model_json_schema()
    grounded = arm in ("D", "E")
    schema = Advice.model_json_schema()
    if grounded:
        del schema["properties"]["observation"]
        schema["required"].remove("observation")
        sys = "Review flow evidence. No verdict. Return JSON with hypothesis, missing, check (one short sentence each), sources (array of top-level evidence keys). State uncertainty. Suggest a defensive check. If partial, state incomplete history. Never assume login outcomes or add overlapping counts. The backend displays facts. Do not repeat numbers or counts in prose."
    else:
        sys = base.split("system\n", 1)[1].split("<|im_end|>", 1)[0]
    if arm in ("A", "E"):
        sys += "\n" + RULES
    if arm in ("B", "E"):
        sys += "\n" + GLOSSARY
    if arm in ("C", "E"):
        for i, (example, h, m, c) in enumerate(EXAMPLES):
            answer = {"hypothesis": h, "missing": m, "check": c, "sources": ["w60"]}
            if not grounded:
                answer = {"observation": f"w60 exact={[8, 2][i]} flows.", **answer}
            sys += "\nExample: " + example + "\n" + json.dumps(answer)
    user = (
        facts(data)
        if grounded
        else base.split("<|im_start|>user\n", 1)[1].split("<|im_end|>", 1)[0]
    )
    return (
        f"<|im_start|>system\n{sys}<|im_end|>\n<|im_start|>user\n{user}<|im_end|>\n<|im_start|>assistant\n",
        schema,
    )


def assemble(case, arm, text):
    obj = json.loads(text)
    if arm in ("D", "E"):
        if "observation" in obj:
            raise ValueError("Model attempted to replace measured facts")
        obj["observation"] = facts(case_data(case))
    return Advice.model_validate(obj)


def run(port, case, arm):
    text, schema = make_input(case, arm)
    body = {
        "model": "vigilbench",
        "prompt": text,
        "raw": True,
        "stream": False,
        "format": schema,
        "options": {
            "num_ctx": 2048,
            "num_thread": 4,
            "num_gpu": 0,
            "num_predict": 224,
            "temperature": 0,
            "seed": 42,
            "stop": ["<|im_end|>"],
        },
    }
    start = time.perf_counter()
    out = request(port, "/api/generate", body)
    row = {
        "case": case,
        "arm": arm,
        "seconds": round(time.perf_counter() - start, 3),
        "generated": out["eval_count"],
        "stop": out["done_reason"],
        "raw": out["response"],
    }
    try:
        obj = assemble(case, arm, row["raw"])
    except (ValidationError, ValueError, TypeError):
        return row | {"valid": False, "refs": False}
    return row | {"valid": True, "refs": set(obj.sources) <= case_data(case).keys()}


def main():
    path = Path("data/llm/prompt_study.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    model = Path(os.environ["VIGIL_MODELS"]) / "qwen2.5-1.5b-instruct-q4_k_m.gguf"
    with model.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != QWEN:
            raise ValueError("Unexpected model")
    rng = random.Random(42)
    rows = []
    with (
        tempfile.TemporaryDirectory(dir=path.parent.resolve()) as tmp,
        path.with_suffix(".log").open("w") as log,
        server("ollama", model, 4, Path(tmp), log) as (_, port, _),
    ):
        run(port, "burst", "control")
        for case in CASES:
            for arm in rng.sample(ARMS, len(ARMS)):
                row = run(port, case, arm)
                rows.append(row)
                path.write_text(json.dumps(rows, indent=2) + "\n")
                print(case, arm, row["seconds"], row["valid"], flush=True)


if __name__ == "__main__":
    main()
