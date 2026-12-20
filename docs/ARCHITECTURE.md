# Workbench architecture

The implemented path uses React, a loopback FastAPI service and SQLite. The offline pipeline produces the optional D-hybrid bundle. The diagram includes planned retrieval and curated references. The current assistant cites feature keys only. The contracts below describe design goals. See the [verified scope](../README.md) for current limits.

## Data flow

```mermaid
flowchart LR
  CSV[Flow CSV] --> V[Map and validate]
  V --> F[Canonical flows]
  F --> T[Offline training and calibration]
  T --> M[Versioned model bundle]
  F --> S[Score flows]
  M --> S
  S --> A[Alerts and statistical context]
  A --> W[Analyst workspace]
  A --> L[Optional local triage]
  K[Curated references] --> L
  L --> W
  W --> N[Notes and verdicts]
```

A single backend owns ingestion, scoring, investigation and reporting. The browser communicates through an API. Training runs separately. Store large flow batches in Parquet and investigation records in SQLite. Keep private data and generated models outside version control.

## Import contract

Each adapter specifies required columns, aliases, source units, conversions, data types and allowed ranges. Display a mapping preview before import. Reject missing required columns or unknown units with a useful explanation. Report accepted rows, rejected rows and reasons. Retain the original row number and import ID for traceability.

For example, 1,500,000 microseconds and 1.5 seconds should map to the same duration when seconds are the canonical unit. Never guess the unit from the number alone.

Separate feature values from flow identity, addresses, ports, timestamps and labels. Keep original event time distinct from processing time. Restrict labels to evaluation and explicit learning review. Show an unevaluated-source warning when a new mapping has no performance evidence.

## Detection and evaluation

1. Freeze the ordered feature schema before training. Split related flows together across training, calibration, validation, test and supplementary sets. Check for duplicate flows across splits. Record split rules, seed and counts.
2. Fit imputation and reference distributions on normal training data only. Fail clearly if a required feature has no valid training values.
3. Train Isolation Forest. Define anomaly score as `-score_samples(x)`. Calibrate on separate normal data. Document the quantile rule and tie handling. Flag only when `score > threshold`.
4. For example, a score of 0.61 against 0.58 yields an alert with margin 0.03. Equality produces no alert. Margin alone does not measure impact.
5. Report actual false-positive rate and recall with raw counts, denominators and label scope on held-out data. Mark undefined metrics as unavailable. A calibration target is no guarantee of test performance.
6. Version feature order, units, imputation values, reference statistics, model, threshold and training configuration together. Reject incompatible bundles. Load only trusted model artifacts.

## Investigation records

| Record | Minimum information |
| --- | --- |
| Import | Source fingerprint, mapping version, counts and validation errors |
| Flow | Import ID, row reference, event time, metadata and features |
| Alert | Flow ID, model version, score, threshold, margin and review status |
| Review | Alert ID, note, verdict, reviewer and update time |
| AI analysis | Alert ID, mode, model, evidence references, hypotheses and limitations |
| Case, later | Linked alerts, timeline, owner and resolution |

Keep workflow status separate from verdict. An analyst may close a review as inconclusive. Use a neutral priority until a documented rule supports ranking. Preserve filter state when opening and closing an alert. Show severity with text as well as color.

## Optional assistance and learning

Give the model only the necessary statistics and approved excerpts. Feature percentiles describe unusual values, not causal contributions. Require separate fields for observations, hypotheses, missing evidence, suggested checks and source IDs. Validate source IDs against retrieved passages. Allow an empty ATT&CK mapping. A timeout or invalid response must leave manual review available.

In learning mode, record the owner's reasoning before revealing AI output or dataset labels. Hide label-bearing filenames and metadata. Compare the verdict with the dataset annotation and allow discussion of disagreement. The owner controls the final verdict.
