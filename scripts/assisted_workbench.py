"""Start a local workbench with a private, temporary CPU-only Ollama instance."""

import hashlib
import logging
import os
import shutil
import subprocess
import tempfile
from contextlib import ExitStack, contextmanager
from functools import partial
from http.client import HTTPException
from pathlib import Path

import uvicorn

from scripts.local_llm import QWEN, server
from vigil.ollama import generate
from vigil.workbench import create_app


@contextmanager
def local_assistant():
    cache = Path.home() / ".cache/vigil/gguf"
    model = Path(os.getenv("VIGIL_MODELS", cache)) / "qwen2.5-1.5b-instruct-q4_k_m.gguf"
    with model.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != QWEN:
            raise ValueError("Unexpected model checksum")
    os.environ.setdefault(
        "VIGIL_OLLAMA_BIN",
        str(cache / "runtime/usr/bin/ollama")
        if (cache / "runtime/usr/bin/ollama").exists()
        else shutil.which("ollama") or "ollama",
    )
    with (
        tempfile.TemporaryDirectory(dir=model.parent) as tmp,
        open(os.devnull, "wb") as log,
        server("ollama", model.resolve(), 4, Path(tmp).resolve(), log) as (_, port, _),
    ):
        yield partial(generate, port)


@contextmanager
def optional_assistant():
    with ExitStack() as stack:
        try:
            assistant = stack.enter_context(local_assistant())
        except (
            OSError,
            ValueError,
            RuntimeError,
            HTTPException,
            subprocess.SubprocessError,
        ):
            logging.getLogger(__name__).warning(
                "Local assistant unavailable. Manual review and backend facts remain enabled."
            )
            assistant = None
        yield assistant


if __name__ == "__main__":
    with optional_assistant() as assistant:
        uvicorn.run(
            create_app(assistant=assistant),
            host="127.0.0.1",
            port=8000,
            access_log=False,
        )
