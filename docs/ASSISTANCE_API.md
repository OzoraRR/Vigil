# Phase 3.6 · Local assistance backend

[Evidence scope](ARCHITECTURE.md#phase-32-evidence-contract) · [Validation](RESPONSE_VALIDATION.md) · [Aggregate run](assistance_e2e.json)

## Run

On a provisioned checkout, start one process from the repository root. The assisted launcher replaces the plain uvicorn command on the same port.

```sh
export POLARS_MAX_THREADS=4 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
uv run --offline --locked python -m scripts.assisted_workbench
```

The launcher expects the [pinned 1.5B GGUF](LOCAL_LLM.md) in ~/.cache/vigil/gguf or VIGIL_MODELS. Set VIGIL_OLLAMA_BIN to a trusted Ollama executable if it is outside the cached runtime and PATH. Use a writable cache with space for temporary registration. The launcher verifies SHA-256 and starts its own CPU-only Ollama on an ephemeral loopback port with cloud disabled. No remote download is requested. Stop the launcher normally to release its runtime and temporary model store. Manual work remains available if setup fails. Plain create_app() serves facts only. The legacy adapter is separate.

## Contract

Use POST /api/ml/{batch}/flows/{flow}/advice with X-Vigil set to local. No request body is needed. The handler ignores client-supplied evidence and closure claims. The local service assumes one trusted user. There is no multi-user authentication.

1. Look up the selected import and flow. Read the permanent verdict state and note presence from SQLite. Reject unknown records with 404, open reviews, drafts and incompatible evidence with 409. The common middleware rejects a missing local header with 403.
2. Project only the required Parquet columns. Match exact, source and destination groups within the import. For 60, 300 and 900 seconds, include the lower bound and exclude the selected start and all ties. Compute the union with a logical OR. Scan only the required columns and time range on demand. A partial flag indicates a window extending before the first observed start of the capture day. Internal gaps, missing sessions and minute-resolution ties can reduce counts.
3. Use stored ML v1.0.0 decisions, scores, thresholds, predicted family when gated and fusion reason. Check version, routing, flags, thresholds and the pinned fusion rule. Advice requires the verified ML bundle. See [security checks](AI_SECURITY.md). This is not a new prediction. Reject packet counts outside the conservative exact-integer range for stored Float32. The benign reference is based on 1,338,835 pure BENIGN training rows, median 4 and P95 41 total packets. Verify it with scripts.packet_reference. No validation or test fitting. The live prompt contains numeric evidence and controlled model terms only. File names, IP addresses, raw ports, annotations, notes and verdicts are excluded.
4. Run Qwen through local Ollama with four CPU threads only on request. Do not hold the database or import lock during inference. At most one guided retry follows an invalid response or runtime failure. The socket timeout is 20 seconds per attempt. Recheck import and closed revision before each call and before returning. A concurrent deletion discards the result.
5. Return batch, flow, revision, evidence, attempts, mode, observation, missing, reasons, sources, hypothesis and check. For validated_selection, the model selects a supported lead and the backend renders text. For backend_only, hypothesis and check are null and sources are empty. Busy or offline requests skip generation. Since [Phase 3.9](AI_QUALITY.md), the first request supplies complete eligible rows and limits field choices. [Phase 3.10](AI_ACCEPTANCE.md) filters out weak contrasts and duplicate checks and verifies membership in the offered set. A no_match result skips generation with zero attempts. The server still validates every returned combination. Failed validation or runtime errors can produce two reasons. No advice is saved. The response is marked no-store. See the [Phase 3.7 interface](design/AI_ASSISTANCE.md).

## End-to-end evidence · 27 December 2026

Run from the root with the same thread settings and VIGIL_CSV_ZIP pointing to the original private archive. Requires the grouped training and validation files, bundled ML model, cached assistant and local Ollama. All case changes use a disposable database. The current script writes [Phase 3.10 aggregates](acceptance_e2e.json) and preserves the [Phase 3.9 run](quality_e2e.json) and original Phase 3.6 report below.

```sh
uv run --offline --locked python -m scripts.packet_reference
uv run --offline --locked python -m scripts.assistance_e2e
uv run --offline --locked pytest -q
```

A real HTTP client exercised loopback Uvicorn, FastAPI, SQLite, Parquet, ML v1.0.0 and Ollama. The validated import had 425,311 rows, with 83,819 attack alerts, 6,245 anomaly reviews and 335,247 unflagged flows. The first, middle and last record by stored order for each of five fusion reasons were selected. This deliberately overrepresents uncommon routes. Fifteen test closures used Inconclusive solely for workflow testing.

| Route | Reviewed | First pass | Recovered on retry | Backend only |
| --- | ---: | ---: | ---: | ---: |
| BOTH_POSITIVE | 3 | 0 | 2 | 1 |
| FUSION_ACCEPTED | 3 | 0 | 3 | 0 |
| FUSION_SUPPRESSED | 3 | 0 | 3 | 0 |
| NEITHER | 3 | 0 | 3 | 0 |
| PCA_ONLY | 3 | 1 | 1 | 1 |

All 30 open/draft requests were denied. Closed reviews survived restart. The 15 requests made 29 local generations, with 13 validated selections and two factual fallbacks after semantic rejections. Median HTTP duration including retries was 4.946 seconds. The 45 window summaries matched independent sorted-index counts on all four fields. Case details were unchanged after assistance. Import deletion removed the disposable Parquet, cleared the catalog and blocked further assistance. Separate tests cover sensitive annotation and note exclusion, timeouts, unavailable runtime, competing requests, deletion during generation and redirects. The grouped test partition was not used.

This run tests wiring and validation. A permitted suggestion is not proof of relevance or model accuracy. Fourteen first attempts failed semantic validation. Review this rate, guided choice constraints and analyst usefulness in later quality work.
