"""Check the duration scale against packet rates without printing flow records."""

import math
import sys
from collections import Counter
from zipfile import ZipFile


def audit(stream):
    header = [s.strip() for s in next(stream).split(b",")]
    indices = [
        header.index(k)
        for k in (
            b"Flow Duration",
            b"Total Fwd Packets",
            b"Total Backward Packets",
            b"Flow Packets/s",
        )
    ]
    counts = Counter()
    for line in stream:
        fields = line.rstrip(b"\r\n").split(b",")
        if len(fields) != len(header):
            counts["wrong_width"] += 1
            continue
        try:
            d, f, b, rate = (float(fields[i]) for i in indices)
        except ValueError:
            counts["empty" if not line.strip(b" ,\t\r\n") else "unreadable"] += 1
            continue
        if d <= 0:
            counts["zero" if d == 0 else "negative"] += 1
        elif math.isclose((f + b) * 1e6 / d, rate, rel_tol=1e-6):
            counts["match"] += 1
        else:
            counts["mismatch"] += 1
    return counts


if __name__ == "__main__":
    total = Counter()
    with ZipFile(sys.argv[1]) as archive:
        for name in archive.namelist():
            if name.lower().endswith(".csv"):
                with archive.open(name) as stream:
                    results = audit(stream)
                    print(name, results, flush=True)
                    total.update(results)
    print(total.total(), total)
