"""Measure warm validation queue requests on a disposable loopback service."""

from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

from scripts.assistance_e2e import serve
from vigil.benchmark import export_validation


def main():
    with TemporaryDirectory() as td:
        p = Path(td)
        export_validation(p / "val.csv")
        with serve(p / "sample.sqlite") as call:
            assert call("POST", "imports", (p / "val.csv").read_bytes())["id"] == 1
            print("ready", flush=True)
            for key, query, body in [
                ("list", "?decision=ATTACK_ALERT&size=25", ""),
                ("id", "?size=25", "#100000"),
                ("status", "?status=Open&size=25", ""),
            ]:
                times = []
                for _ in range(12):
                    start = perf_counter()
                    result = call("POST", "1/flows" + query, body)
                    times.append((perf_counter() - start) * 1000)
                print(key, result["total"], round(median(times[2:]), 2), flush=True)


if __name__ == "__main__":
    main()
