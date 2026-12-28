"""Check indexed release paths, cleared notebooks and version consistency."""

import argparse
import json
import subprocess
import tomllib
from pathlib import Path

PRIVATE_SUFFIXES = {
    ".zip",
    ".tar",
    ".gz",
    ".xz",
    ".bz2",
    ".7z",
    ".rar",
    ".zst",
    ".tgz",
    ".tmp",
    ".removed",
    ".bak",
    ".p12",
    ".pfx",
    ".der",
    ".safetensors",
    ".onnx",
    ".pt",
    ".pth",
    ".pickle",
    ".ndjson",
    ".jsonl",
    ".parquet",
    ".joblib",
    ".gguf",
    ".pkl",
    ".db",
    ".sqlite",
    ".sqlite3",
    ".pem",
    ".key",
    ".npz",
    ".npy",
    ".pcap",
    ".pcapng",
    ".log",
    ".pyc",
}


def forbidden(path):
    name = path.name.lower()
    if any(
        part.lower()
        in {"artifacts", "data", "logs", "node_modules", ".venv", "__pycache__"}
        for part in path.parts
    ):
        return True
    if name.startswith((".env", "id_rsa", "id_ed25519", "id_ecdsa", "id_dsa")) or any(
        ext in name for ext in (".db-", ".sqlite-", ".sqlite3-")
    ):
        return True
    if path.suffix.lower() == ".csv":
        return path.as_posix() not in {
            "tests/fixtures/cic.csv",
            "tests/fixtures/demo.csv",
            "tests/fixtures/seconds.csv",
        }
    return path.suffix.lower() in PRIVATE_SUFFIXES


def check(tag=None):
    version = tomllib.loads(Path("pyproject.toml").read_text())["project"]["version"]
    if json.loads(Path("web/package.json").read_text())["version"] != version:
        raise ValueError("Application versions disagree")
    if Path("RELEASE.md").read_text().splitlines()[0] != f"# Vigil {version}":
        raise ValueError("Release notes do not match the application version")
    if tag is not None and tag != f"v{version}":
        raise ValueError("Tag does not match the application version")
    names = (
        subprocess.check_output(["git", "ls-files", "-z"])
        .decode()
        .strip("\0")
        .split("\0")
    )
    for name in names:
        path = Path(name)
        if forbidden(path) or path.is_symlink():
            raise ValueError(f"Review tracked path: {name}")
        if path.suffix == ".ipynb" and any(
            cell.get("outputs") or cell.get("execution_count") is not None
            for cell in json.loads(path.read_text())["cells"]
        ):
            raise ValueError("Clear notebook output before release")
    print(f"Vigil {version}: {len(names)} tracked paths checked")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag")
    check(parser.parse_args().tag)
