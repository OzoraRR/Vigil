# Vigil

Vigil is a single-analyst workbench for offline network flow investigations. Import a CSV, inspect anomaly evidence, save notes, record a verdict and compare it with an optional annotation. The analyst owns the decision.

![Synthetic investigation in Vigil](docs/workbench.png)

[Watch the synthetic walkthrough](docs/demo.webm) · [Architecture](docs/ARCHITECTURE.md) · [Experiment report](docs/SPRINT_2_1.md)

## Run locally

Use Python 3.12, uv, Node 24 and pnpm 12.29. Run from the repository root.

```sh
uv sync --locked
pnpm --dir web install --frozen-lockfile
pnpm --dir web build
uv run --locked uvicorn vigil.workbench:create_app --factory --host 127.0.0.1 --port 8000
```

Open [Vigil](http://127.0.0.1:8000). Keep the service on loopback on a trusted single-user machine. There is no login, tenant isolation or database encryption. SQLite stores alerts, annotations, review text and import reports in data/vigil.sqlite. Protect that directory and retain the original CSV privately. The browser sends its decoded text to the local service. Source hashes use the UTF-8 encoding of that text. Record numbers include the header as record 1.

## First investigation

1. Choose **Explore sample** or **Import CSV → Use synthetic sample**. Preview the mapping. Confirm seconds and both packet directions.
2. Run the investigation. Expect 11 accepted records, one rejection and five alerts. Inspect the rejected negative duration in the import report.
3. Select a flow and compare its observed values to the training median and 95th percentile. A high count could be an approved transfer. Explain which host information would help confirm it.
4. Save notes with **Keep open** before changing alerts. Select **Inconclusive** and save to close permanently. Inspect the annotation, then try **Simulation**. Reload and filter by **Closed** to check persistence.

Independent review locks assistance until a verdict is recorded. The application hides the label until closure in both modes. This is a learning aid. Someone with the input file or local database can read annotations directly.

## Detector choices

| Profile | Required input | Interpretation |
| --- | --- | --- |
| Mapped | Three distinct numeric columns for duration (s or us) and forward and backward packet counts | Synthetic training and separate synthetic calibration for workflow practice |
| CIC | Flow Duration in us, Total Fwd Packets, Total Backward Packets | Same practice detector using CIC column names |
| D-hybrid | Original CICIDS2017 layout with the 30 D features, timestamp, source and destination IP, destination port and a trusted local bundle | Experimental offline model with preceding-minute activity |

The interactive importer accepts UTF-8 CSV up to 8 MB and 10,000 records. The optional Label column is excluded from scoring. Use the offline experiment for the complete ZIP. D-hybrid requires data/sprint21/r1/selected.joblib from the [reproduction steps](docs/SPRINT_2_1.md). Never load a Joblib artifact from an untrusted source. Interactive scoring rejects incomplete or negative measurements and reconstructs history from accepted rows in this import alone. Cropped captures can change scores. The desktop workflow does not reproduce full-dataset metrics.

D-hybrid reached 89.03% temporal validation recall. Historical Friday replay reached 90.71% recall at 8.01% false positives, exceeding the experimental 2% limit. Bot and web attacks were missed. This prototype cannot support production decisions or unattended blocking.

## Optional assistance

Simulation generates a deterministic example without inference. For an existing local Ollama installation, set VIGIL_OLLAMA to an installed model tag before starting the service. The adapter sends numeric evidence to the loopback generation endpoint, checks structured fields and evidence keys, and times out after 20 seconds. It does not send flow identities, labels or analyst notes. Suggested explanations require human verification. A live runtime was unavailable during local verification. No model recommendation or latency claim is made.

## Verify

```sh
uv run --locked pytest -q
uv run --locked playwright install chromium --only-shell
uv run --locked python -m scripts.demo
```

Build the UI first. The browser check starts a temporary loopback server and disposable database. Set VIGIL_CAPTURE=1 to regenerate the synthetic screenshot and recording. Fixture checks require neither CICIDS2017 nor local AI.

## Run the offline experiment

```sh
uv sync --locked
uv run --locked pytest -q
uv run --locked python -m vigil.sprint2
```

The command trains and evaluates 20 configurations using the local archive. It prints the output folder. Keep data, reports and model files local. The notebook also runs this workflow if no compatible reports exist. Generate Sprint 2.1 reports separately before executing the final notebook section.

## Reproduce the initial audit

Install uv and run from the repository root.

```sh
uv sync --locked
uv run --locked pytest -q
uv run --locked python -m vigil.audit ~/Downloads/GeneratedLabelledFlows.zip
```

The project pins Python 3.12. uv isolates dependencies in .venv. Keep the ZIP outside the repository. Tests use synthetic records only.

The audit assumes the unquoted numeric layout of the supplied export. It checks whether total packets divided by duration in seconds agrees with Flow Packets/s within relative tolerance 1e-6. This is an internal consistency check, not verification of dataset provenance. Zero duration prevents a rate check. No flow identifiers or labels are printed.

See [progress](docs/PROGRESS.md) and [decisions](docs/DECISIONS.md).

## Sprint 1 import verification

```sh
uv run --locked python -m vigil.check_archive ~/Downloads/GeneratedLabelledFlows.zip
```

This command streams all CSV members, checks each rejection report against its counters and prints the path to a local summary. Each run uses a new directory under logs/. The supplied WebAttacks member requires a decoding choice for byte 0x96. This archive check uses Windows-1252 for that member and UTF-8 with optional BOM elsewhere. The encoding choice is specific to this export.

| Source | Canonical field | Rule |
| --- | --- | --- |
| Flow Duration | duration_s | Microseconds converted to finite seconds, zero or greater |
| Total Fwd Packets | fwd_packets | Nonnegative integer |
| Total Backward Packets | bwd_packets | Nonnegative integer |

All three fields are required exactly once after trimming header whitespace. At least one packet is required across both directions. Zero duration is valid, but a rate cannot be derived from it. The importer validates and counts flows without retaining accepted rows. Report record numbers start at 2. Labels and unused fields do not enter validation. The optional Mapping argument to import_csv supports explicit column names and units us or s. Only synthetic data was used for alternate layouts.

## Local notebooks in VS Code

Install the Python and Jupyter extensions. From the project root, run:

```sh
uv sync --locked
uv run --locked python -m ipykernel install --user --name vigil --display-name "Python (Vigil)"
```

Open [01 / Data exploration](notebooks/01_data_exploration.ipynb), select **Python (Vigil)** and use **Run All**. The initial synthetic check expects two accepted and two rejected records. The remaining cells require the local archive in Downloads or a VIGIL_CSV_ZIP path. Open the project folder in VS Code so it can discover .venv. Re-register the kernel if the checkout moves. Clear outputs before committing. Keep real data local.
