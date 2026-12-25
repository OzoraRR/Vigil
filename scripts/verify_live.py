"""Verify API parity on the validation split without persisting any import."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient

from vigil.benchmark import export_validation
from vigil.workbench import create_app


def main():
    reference = json.loads(Path("docs/evaluation_results.json").read_text())[
        "validation"
    ]
    counts = {
        "ATTACK_ALERT": reference["alerts"]["tp"] + reference["alerts"]["fp"],
        "ANOMALY_REVIEW": reference["fusion"]["review_fp"]
        + reference["fusion"]["recovered"],
        "UNFLAGGED": reference["queue"]["tn"] + reference["queue"]["fn"],
    }
    with TemporaryDirectory(dir="data/phase1") as td:
        path = Path(td) / "validation.csv"
        export_validation(path)
        with TestClient(
            create_app(Path(td) / "qa.sqlite"), headers={"x-vigil": "local"}
        ) as client:
            response = client.post("/api/ml/imports", content=path.read_bytes())
            response.raise_for_status()
            info = client.get("/api/ml/imports").json()[0]
            assert info["stats"]["totals"] == counts
            for decision, total in counts.items():
                result = client.get(
                    "/api/ml/1/flows", params={"decision": decision, "page": 20}
                ).json()
                assert result["total"] == total and len(result["rows"]) == 100
            print(counts, info["bytes"])


if __name__ == "__main__":
    main()
