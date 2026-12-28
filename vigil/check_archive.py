"""Reproduce the Sprint 1 import check on GeneratedLabelledFlows.zip."""

import csv
import sys
from collections import Counter
from io import TextIOWrapper
from pathlib import Path
from uuid import uuid4
from zipfile import ZipFile

from vigil.importer import import_stream


def check_archive(path: Path) -> Path:
    folder = Path("logs") / f"cic_{uuid4().hex}"
    folder.mkdir(parents=True)
    summary = folder / "summary.csv"
    results = []
    with ZipFile(path) as archive:
        for member in archive.infolist():
            name = Path(member.filename).name
            if not name.lower().endswith(".csv"):
                continue
            encoding = "cp1252" if "WebAttacks" in name else "utf-8-sig"
            with (
                archive.open(member) as raw,
                TextIOWrapper(raw, encoding=encoding, newline="") as stream,
            ):
                accepted, reasons, log = import_stream(stream, name, log_dir=folder)
            with log.open(newline="", encoding="utf-8") as report:
                written = Counter()
                previous = 1
                for row in csv.DictReader(report):
                    number = int(row["row_number"])
                    if (
                        row["source"] != name
                        or not previous < number <= accepted + reasons.total() + 1
                    ):
                        raise ValueError("Invalid source reference")
                    previous = number
                    written[row["reason"]] += 1
            if written != reasons:
                raise ValueError("Rejection counts do not match report")
            results.append(
                [
                    name,
                    encoding,
                    accepted,
                    reasons.total(),
                    reasons["MISSING_REQUIRED_VALUE"],
                    reasons["NEGATIVE_DURATION"],
                    log.name,
                ]
            )
    if not results:
        raise ValueError("No CSV members found")
    with summary.open("x", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(
            [
                "source",
                "encoding",
                "accepted",
                "rejected",
                "missing",
                "negative_duration",
                "report",
            ]
        )
        writer.writerows(results)
    return summary


if __name__ == "__main__":
    print(check_archive(Path(sys.argv[1])))
