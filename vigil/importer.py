"""Stream mapped CSV records and report validation failures locally."""
import csv
from collections import Counter
from pathlib import Path
from typing import TextIO
from uuid import uuid4

from vigil.errors import FlowValidationError
from vigil.mapping import CIC, Mapping
from vigil.parser import parse_flow


def import_csv(file_path: str, source: Mapping = CIC, *, encoding: str = "utf-8-sig") -> None:
    with open(file_path, newline="", encoding=encoding) as file:
        import_stream(file, Path(file_path).name, source)


def import_stream(file: TextIO, name: str, source: Mapping = CIC,
                  log_dir: Path = Path("logs")) -> tuple[int, Counter, Path]:
    reader = csv.reader(file, strict=True)
    header = next(reader, None)
    if not header:
        raise ValueError("Missing CSV header")
    mapping = source.preview(header)
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / f"import_errors_{uuid4().hex}.csv"
    accepted = rejected = 0
    max_errors = 10
    reasons = Counter()

    with log_path.open("x", newline="", encoding="utf-8") as log_file:
        writer = csv.writer(log_file)
        writer.writerow(["source", "row_number", "reason"])
        for row_number, row in enumerate(reader, start=2):
            try:
                parse_flow(row, mapping, source.unit)
                accepted += 1
            except FlowValidationError as error:
                rejected += 1
                reasons[error.code] += 1
                writer.writerow([name, row_number, error.code])
                if rejected <= max_errors:
                    print(f"Row {row_number}: {error.code}")

    print(f"Accepted: {accepted}")
    print(f"Rejected: {rejected}")
    print(f"Error log: {log_path}")
    return accepted, reasons, log_path
