"""Replay Phase 3.4 scenarios with isolated Ollama and typed claim validation."""

import argparse
import hashlib
import json
import os
import tempfile
import time
from dataclasses import asdict
from pathlib import Path

from pydantic import ValidationError

from scripts.local_llm import QWEN, request, server
from scripts.prompt_study import CASES, case_data
from vigil.advice import Evidence, review


def scenarios():
    for name in CASES:
        data = case_data(name)
        if name == "overlap":
            try:
                Evidence.model_validate(data)
            except ValidationError:
                yield name, None
            else:
                raise AssertionError("Recheck historical fixture")
            data["w900"]["unique"] = 39
            name = "overlap_corrected"
        yield name, Evidence.model_validate(data)
    for name in ("equal_p95", "single_repeat", "partial_zero", "later_matches"):
        data = case_data("quiet")
        data["packets"]["observed"] = 40
        if name == "single_repeat":
            for key in ("w60", "w300", "w900"):
                data[key].update(exact=1, src=1, dst=1, unique=1)
        elif name == "partial_zero":
            data["w900"]["partial"] = True
        elif name == "later_matches":
            data["w900"].update(exact=6, src=6, dst=6, unique=6)
        yield name, Evidence.model_validate(data)


def generate(port, text, schema):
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
    out = request(port, "/api/generate", body, timeout=20)
    if (
        not isinstance(out, dict)
        or out.get("done_reason") != "stop"
        or not isinstance(out.get("response"), str)
    ):
        raise RuntimeError("Incomplete generation")
    return out["response"]


def run(port, name, e, guided):
    attempts = []

    def call(text, schema):
        output = generate(port, text, schema)
        attempts.append(output)
        return output

    start = time.perf_counter()
    result = review(e, call, closed=True, guided=guided)
    return {
        "case": name,
        "seconds": round(time.perf_counter() - start, 3),
        "raw": attempts,
        **asdict(result),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generic", action="store_true")
    guided = not parser.parse_args().generic
    path = Path(
        "data/llm/validation_study.json"
        if guided
        else "data/llm/validation_generic.json"
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    model = Path(os.environ["VIGIL_MODELS"]) / "qwen2.5-1.5b-instruct-q4_k_m.gguf"
    with model.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != QWEN:
            raise ValueError("Unexpected model")
    rows = []
    with (
        tempfile.TemporaryDirectory(dir=path.parent.resolve()) as tmp,
        path.with_suffix(".log").open("w") as log,
        server("ollama", model, 4, Path(tmp), log) as (_, port, _),
    ):
        run(port, "warmup", Evidence.model_validate(case_data("burst")), guided)
        for name, e in scenarios():
            row = (
                run(port, name, e, guided)
                if e
                else {"case": name, "mode": "invalid_input"}
            )
            rows.append(row)
            path.write_text(json.dumps(rows, indent=2) + "\n")
            print(name, row["mode"], row.get("reasons"), flush=True)


if __name__ == "__main__":
    main()
