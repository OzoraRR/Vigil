"""CPU benchmark for D43. Synthetic inputs only. No access to the workbench database."""

import argparse
import hashlib
import json
import os
import re
import signal
import socket
import subprocess
import tempfile
import time
from contextlib import contextmanager
from http.client import HTTPConnection
from pathlib import Path
from statistics import median

from vigil.workbench import Advice

QWEN = "6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e"
SMOKE = "270cba1bd5109f42d03350f60406024560464db173c0e387d91f0426d3bd256d"
CASES = {
    "burst": [(72, 90, 84, 95), (73, 121, 115, 145), (75, 155, 140, 189)],
    "sustained": [(1, 3, 2, 4), (6, 14, 10, 17), (19, 39, 31, 48)],
    "partial": [(0, 1, 0, 1), (0, 1, 0, 1), (0, 1, 0, 1)],
}
FIELDS = ["exact", "src", "dst", "unique"]


def evidence(case):
    data = {}
    for w, counts in zip((60, 300, 900), CASES[case], strict=True):
        data[f"w{w}"] = dict(zip(FIELDS, counts, strict=True)) | {
            "partial": case == "partial" and w > 60
        }
    data["packets"] = {
        "observed": {"burst": 420, "sustained": 26, "partial": 3}[case],
        "benign_p95": 40,
    }
    data["detector"] = {"queue": "Anomaly review", "pca_error": 0.08, "threshold": 0.05}
    return data


def prompt(case, trial):
    return f"""<|im_start|>system
Synthetic exercise {trial}. Review network flow evidence, not intent. No verdict. Return one JSON object with observation, hypothesis, missing, check (each one short sentence), sources (array of top-level evidence keys). In observation quote exact count at 60 seconds using "w60 exact=N". If partial state incomplete history in missing. State uncertainty. Suggest a defensive check. Never assume login outcomes or add overlapping counts.<|im_end|>
<|im_start|>user
wN = preceding N seconds. exact = same source, destination, destination port and protocol. src and dst count each side, unique is the union. partial means incomplete capture. {json.dumps(evidence(case), separators=(",", ":"))}<|im_end|>
<|im_start|>assistant
"""


def validate(text, case):
    try:
        obj = Advice.model_validate_json(text)
    except ValueError:
        return False, False
    return True, set(obj.sources) <= evidence(case).keys()


def inspect_claims(text, case):
    valid, refs = validate(text, case)
    if not valid:
        return {"schema": False, "refs": False, "count": False, "partial": False}
    answer = Advice.model_validate_json(text)
    match = re.search(r"\bw60\s+exact\s*=\s*(\d+)\b", answer.observation, re.IGNORECASE)
    count = bool(
        match and int(match[1]) == CASES[case][0][0] and "w60" in answer.sources
    )
    partial = case != "partial" or bool(
        re.search(r"partial|incomplete", answer.missing, re.IGNORECASE)
    )
    return {"schema": True, "refs": refs, "count": count, "partial": partial}


def request(port, path, body=None, timeout=90):
    connection = HTTPConnection("127.0.0.1", port, timeout=timeout)
    try:
        connection.request(
            "GET" if body is None else "POST",
            path,
            None if body is None else json.dumps(body),
            {"Content-Type": "application/json"},
        )
        response = connection.getresponse()
        if response.status != 200:
            raise RuntimeError(f"{path} HTTP {response.status}: {response.read(250)!r}")
        return json.loads(response.read(131072))
    finally:
        connection.close()


def resources(pid):
    # Sum the private benchmark process group, including Ollama's model runner.
    ticks = rss = 0
    for path in Path("/proc").glob("[0-9]*/stat"):
        try:
            fields = path.read_text().rsplit(")", 1)[1].split()
            if int(fields[2]) == pid:
                ticks += int(fields[11]) + int(fields[12])
                rss += int(fields[21])
        except (OSError, UnicodeError):
            continue
    return ticks / os.sysconf("SC_CLK_TCK"), rss * os.sysconf("SC_PAGE_SIZE") / 2**20


@contextmanager
def server(runtime, model, threads, directory, log):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    env = os.environ.copy()
    ollama = runtime == "ollama"
    if ollama:
        exe = env["VIGIL_OLLAMA_BIN"]
        env.update(
            HOME=str(directory),
            OLLAMA_HOST=f"127.0.0.1:{port}",
            OLLAMA_MODELS=str(directory / "models"),
            OLLAMA_NO_CLOUD="1",
            OLLAMA_NUM_PARALLEL="1",
        )
        cmd = [exe, "serve"]
    else:
        cmd = [
            env["VIGIL_LLAMA"],
            "-m",
            str(model),
            "-t",
            str(threads),
            "-tb",
            str(threads),
            "-ngl",
            "0",
            "-np",
            "1",
            "-c",
            "2048",
            "--no-ui",
            "--no-cache-prompt",
            "-cram",
            "0",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
        ]
    start = time.perf_counter()
    process = subprocess.Popen(
        cmd, env=env, stdout=log, stderr=log, start_new_session=True
    )
    try:
        while True:
            if process.poll() is not None or time.perf_counter() - start > 90:
                raise RuntimeError("Runtime did not start")
            try:
                request(port, "/api/version" if ollama else "/health", timeout=2)
                break
            except (OSError, RuntimeError):
                time.sleep(0.1)
        startup = time.perf_counter() - start
        if ollama:
            spec = directory / "Modelfile"
            spec.write_text(f"FROM {model}\n")
            subprocess.run(
                [exe, "create", "vigilbench", "-f", str(spec)],
                check=True,
                env=env,
                stdout=log,
                stderr=log,
                timeout=150,
            )
        yield process.pid, port, startup
    finally:
        if process.poll() is None:
            os.killpg(process.pid, signal.SIGTERM)
            try:
                process.wait(10)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()


def measure(runtime, threads, pid, port, case, trial, smoke):
    text = "Once upon a time" if smoke else prompt(case, trial)
    limit = 8 if smoke else 224
    schema = Advice.model_json_schema()
    cpu, _ = resources(pid)
    start = time.perf_counter()
    if runtime == "ollama":
        body = {
            "model": "vigilbench",
            "prompt": text,
            "raw": True,
            "stream": False,
            "options": {
                "num_ctx": 2048,
                "num_thread": threads,
                "num_gpu": 0,
                "num_predict": limit,
                "temperature": 0,
                "seed": 42,
                "stop": ["<|im_end|>"],
            },
        }
        if not smoke:
            body["format"] = schema
        out = request(port, "/api/generate", body)
        generated = out["response"]
        n = out["eval_count"]
        seconds = out["eval_duration"] / 1e9
    else:
        body = {
            "prompt": text,
            "temperature": 0,
            "seed": 42,
            "n_predict": limit,
            "cache_prompt": False,
            "stop": ["<|im_end|>"],
        }
        if not smoke:
            body["json_schema"] = schema
        out = request(port, "/completion", body)
        generated = out["content"]
        n = out["timings"]["predicted_n"]
        seconds = out["timings"]["predicted_ms"] / 1000
    elapsed = time.perf_counter() - start
    after, rss = resources(pid)
    return {
        "case": case,
        "wall_s": round(elapsed, 4),
        "cpu_s": round(after - cpu, 3),
        "rss_mib": round(rss, 1),
        "tokens": n,
        "tokens_s": round(n / seconds, 2) if seconds else None,
        **inspect_claims(generated, case),
        "text": generated,
    }


def run(model, smoke, output):
    with model.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != (SMOKE if smoke else QWEN):
        raise ValueError("Model checksum mismatch")
    output.parent.mkdir(exist_ok=True, parents=True)
    report = {"sha256": digest, "smoke_only": smoke, "results": []}
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        for runtime, threads in [
            ("llama", 4),
            ("ollama", 8),
            ("llama", 8),
            ("ollama", 4),
        ]:
            entry = {"runtime": runtime, "threads": threads}
            try:
                with (
                    output.with_suffix(".log").open("a") as log,
                    server(runtime, model, threads, Path(tmp), log) as (
                        pid,
                        port,
                        startup,
                    ),
                ):
                    entry["startup_s"] = round(startup, 3)
                    entry["first"] = measure(
                        runtime, threads, pid, port, "burst", 0, smoke
                    )
                    rows = [
                        measure(runtime, threads, pid, port, k, i, smoke)
                        for i, k in enumerate(list(CASES) * (1 if smoke else 2), 1)
                    ]
                    entry["warm"] = rows
                    entry["summary"] = {
                        k: round(median(r[k] for r in rows), 3)
                        for k in ("wall_s", "cpu_s", "tokens_s")
                    }
                    entry["summary"].update(
                        rss_mib=max(r["rss_mib"] for r in rows),
                        valid=sum(r["schema"] and r["refs"] for r in rows),
                        checks=sum(
                            r["refs"] and r["count"] and r["partial"] for r in rows
                        ),
                    )
                    print(runtime, threads, entry["summary"], flush=True)
            except (
                OSError,
                RuntimeError,
                ValueError,
                KeyError,
                subprocess.SubprocessError,
            ) as exc:
                entry["error"] = str(exc)
                print(runtime, threads, exc, flush=True)
            report["results"].append(entry)
            output.write_text(json.dumps(report, indent=2) + "\n")
    if any("error" in e for e in report["results"]):
        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    run(args.model.resolve(), args.smoke, args.output.resolve())
