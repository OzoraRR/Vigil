# Vigil

Vigil is a single-analyst workbench for offline network flow investigations. Import a CSV, inspect attack alerts and anomaly reviews, save notes, record a verdict and compare it with an optional annotation. The analyst owns the decision.

[ML 1.0.0 model card](docs/MODEL_CARD.md) · [Offline inference](docs/INFERENCE.md) · [Reproduction](docs/REPRODUCIBILITY.md) · [Audit](docs/MODEL_AUDIT.md)

![ML workbench with synthetic data](docs/design/live-overview.png)

[Watch a synthetic investigation with local Qwen](docs/investigation.webm) · [Architecture](docs/ARCHITECTURE.md) · [Release checks](docs/RELEASE_CHECKS.md) · [Security](SECURITY.md)

## What the analyst sees

A binary classifier flags attacks. Only those flows enter family classification. An independent PCA detector can surface unusual traffic for review. Fusion keeps attack alerts and anomaly reviews separate. Close a case with your reasoning before requesting optional AI assistance. The assistant can suggest a follow-up check and cannot revise the verdict.

On the [locked CICIDS-2017 evaluation](docs/EVALUATION.md), attack alerts reached 99.98% recall with a 0.1021% false positive rate. Including anomaly reviews raised the false positive rate to 1.8799%. Botnet precision was about 62%. These figures describe one session-grouped split. Performance on a new network is unknown.

## Run locally

Application 1.0.1 uses the frozen ML 1.0.0 bundle. [Release notes](RELEASE.md) describe the maintenance changes. If upgrading a dedicated notebook environment, synchronize the notebook group and restart the kernel to remove the old plotting dependencies.

Use Python 3.12, uv, Node 24 and pnpm 12.29. Run from the repository root.

```sh
umask 077
uv sync --locked
pnpm --dir web install --frozen-lockfile
pnpm --dir web build
export POLARS_MAX_THREADS=4 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
uv run --locked uvicorn vigil.workbench:create_app --factory --host 127.0.0.1 --port 8000 --no-access-log
```

Open [Vigil](http://127.0.0.1:8000). Keep the service on loopback on a trusted single-user machine. There is no login, tenant isolation or database encryption. The main UI requires the trusted local ML 1.0.0 bundle. See [live integration and tests](docs/LIVE.md). Select Import CSV → Use synthetic sample → Run analysis. Metadata, 98 features, results and reviews persist locally until deletion. The source CSV is not retained.

### Choose a walkthrough

| Local resources | Steps | Expected result |
| --- | --- | --- |
| Clean checkout | **Try the sample without the ML bundle** → **Explore sample** → preview mapping → run investigation | 11 accepted, 1 rejected, 5 alerts in the [legacy demo](docs/demo.webm) |
| Verified private bundle under `artifacts/vigil-ml-v1.0.0` | **Import CSV** → **Use synthetic sample** → **Run analysis** | 150 flows with 6 attack alerts, 106 anomaly reviews and 38 unflagged flows |
| Bundle and verified Qwen runtime | Use the [assisted launcher](docs/ASSISTANCE_API.md), close a synthetic case, expand **AI assistance** and generate analysis | Read-only guidance or an explicit fallback |

The repository contains source, synthetic examples and aggregate evidence. Obtain private artifacts only from your trusted local build. See [reproduction limits](docs/REPRODUCIBILITY.md).

## Legacy workbench

The original walkthrough below uses [legacy mode](http://127.0.0.1:8000/legacy.html). It remains available without the private ML bundle. SQLite stores alerts, annotations, review text and import reports in data/vigil.sqlite. Protect that directory and retain the original CSV privately. The browser sends its decoded text to the local service. Source hashes use the UTF-8 encoding of that text. Record numbers include the header as record 1.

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

The current ML workspace has an [optional local assistance API](docs/ASSISTANCE_API.md) for closed cases. Run the assisted launcher to use the verified Qwen package. Open [AI assistance](docs/design/AI_ASSISTANCE.md) under a closed verdict and select Generate analysis.

### Legacy prototype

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

The command trains and evaluates 20 configurations using the local archive. It prints the output folder. Keep data, reports and model files local. This is the historical Sprint 2 workflow. The current notebook reads aggregate evidence.

## Reproduce the initial audit

Install uv and run from the repository root.

```sh
uv sync --locked
uv run --locked pytest -q
uv run --locked python -m vigil.audit ~/Downloads/GeneratedLabelledFlows.zip
```

The project pins Python 3.12. uv isolates dependencies in .venv. Keep the ZIP outside the repository. Fixture tests use synthetic records. Integration tests can use local artifacts.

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
uv sync --locked --group notebook
uv run --locked --group notebook python -m ipykernel install --user --name vigil --display-name "Python (Vigil)"
```

Open [01 / Data exploration](notebooks/01_data_exploration.ipynb), select **Python (Vigil)** and use **Run All**. The Phase 1 report uses aggregate files in docs and requires no private archive. Open the project folder in VS Code so it can discover .venv. Re-register the kernel if the checkout moves. Clear outputs before committing. Keep real data local.
