"""Direct loopback requests to a separately managed local model. No redirects."""

import json
from http.client import HTTPConnection


def _object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate runtime field")
    return result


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
            raise RuntimeError(f"Local runtime HTTP {response.status}")
        payload = response.read(131073)
        if len(payload) > 131072:
            raise RuntimeError("Oversized model response")
        try:
            return json.loads(payload, object_pairs_hook=_object)
        except (ValueError, RecursionError):
            raise RuntimeError("Invalid local runtime response") from None
    finally:
        connection.close()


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
        or out.get("done") is not True
        or "error" in out
        or out.get("done_reason") != "stop"
        or not isinstance(out.get("response"), str)
    ):
        raise RuntimeError("Incomplete generation")
    return out["response"]
