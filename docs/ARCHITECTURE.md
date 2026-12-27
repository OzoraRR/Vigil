# Workbench architecture

The implemented path uses React, a loopback FastAPI service and SQLite. The offline pipeline produces the optional D-hybrid bundle. The diagram includes planned retrieval and curated references. The current assistant cites feature keys only. The contracts below describe design goals. See the [verified scope](../README.md) for current limits.

## Locked detection design

[D25](DECISIONS.md) fixes the target workflow. The current workbench implements anomaly scoring and investigation. The [ML workbench](LIVE.md) now runs supervised classification, PCA and decision fusion locally. Historical profiles remain isolated.

```mermaid
flowchart TD
  CSV[Network flow CSV] --> V[Map and validate]
  V --> F[Feature engineering and selection]
  F --> B[Binary classifier]
  F --> A[Anomaly detector]
  B -->|ATTACK| C[Attack family classifier]
  B -->|BENIGN| D[Decision fusion]
  C --> D
  A --> D
  D --> R[Benign or unflagged record]
  D --> W[Investigation queue with evidence]
  W --> N[Analyst notes and verdict]
  W -.-> L[Optional local assistance subject to review mode]
  L -.-> N
```

Retain the binary decision and confidence at fusion. A BENIGN result skips only the family classifier. A conflicting anomaly remains visible for review without an inferred attack family. A binary false positive can receive a spurious family label. A normal anomaly score cannot prove innocence. Both detectors may miss the same attack. Preserve the independent-review lock until verdict.

Measure binary false negatives and false positives, conditional family accuracy, end-to-end correct family recall, additional attacks surfaced by anomaly detection, joint misses and total false alerts on the same session-disjoint evaluation rows. Count each flow once. Keep thresholds experimental until verified.

A single backend owns ingestion, scoring, investigation and reporting. The browser communicates through an API. Training runs separately. Store large flow batches in Parquet and investigation records in SQLite. Keep private data and generated models outside version control.

## Import contract

Each adapter specifies required columns, aliases, source units, conversions, data types and allowed ranges. Display a mapping preview before import. Reject missing required columns or unknown units with a useful explanation. Report accepted rows, rejected rows and reasons. Retain the original row number and import ID for traceability.

For example, 1,500,000 microseconds and 1.5 seconds should map to the same duration when seconds are the canonical unit. Never guess the unit from the number alone.

Separate feature values from flow identity, addresses, ports, timestamps and labels. Keep original event time distinct from processing time. Use labels for supervised targets, split controls, evaluation and explicit learning review. Exclude labels from input features and assistant prompts. Show an unevaluated-source warning when a new mapping has no performance evidence.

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

## Phase 3.2 evidence contract

[Scope D41](DECISIONS.md) applies to optional analysis requested after permanent closure. [Live backend integration](ASSISTANCE_API.md) is available on request for closed reviews. Build a fresh evidence summary on the backend and keep model decisions and analyst records read-only.

| Evidence | Proposed representation |
| --- | --- |
| Selected flow | Allowlisted numeric measurements, feature IDs and units |
| ML outputs | Model version, scores, applicable thresholds and fusion reason. Omit family when skipped. |
| Normal reference | Version-matched benign training median and P95 per feature. Mark unavailable if absent or incompatible. |
| Related activity | Matching rule, window, number of other flows, distinct counts and coverage limitations |

[D42](DECISIONS.md) defines three overlapping groups within the same import. Preserve the recorded direction.

| Group | Match against the selected flow |
| --- | --- |
| Exact | Same source IP, destination IP, destination port and protocol. Source port may vary. |
| Source | Same source IP across all destinations, ports and protocols. |
| Destination | Same destination IP across all sources, ports and protocols. |

Count each flow ID once per group per window. A combined count must use the union of matching IDs. For example, four earlier flows matching respectively the exact tuple, the same endpoint pair on another port, only the source and only the destination yield 1 exact, 3 source, 3 destination and 4 unique flows. The intersection of source and destination includes both of the first two flows.

[D43](DECISIONS.md) selects 1, 5 and 15 minutes. Reserve the extra hour for the later LLM quality comparison. Count starts using [t − window, t) at the selected timestamp t. Never sum overlapping windows. Report incomplete history and distinguish missing data from zero matches. An observed endpoint does not identify a person. Flow counts do not measure authentication failures.

Use endpoints locally for grouping. Exclude raw addresses, labels, filenames, notes, verdicts and raw rows from prompts. Require evidence references and explicit uncertainty. Do not retrieve external material in this phase.

## Phase 3.4 prompt experiment

[D45](DECISIONS.md) separates backend-rendered facts from model-generated hypotheses, missing evidence, suggested checks and evidence references. A model must not override the facts. The [offline comparison](PROMPT_STUDY.md) does not activate assistance on the live workspace.

## Phase 3.5 validation boundary

[Six-layer validation](RESPONSE_VALIDATION.md) implements D46 in an offline anomaly-review prototype. Reject impossible input before prompting. The model selects a constrained evidence-linked lead. Only validated selections can render approved text. Use a single correction attempt and then facts alone on failure. Phase 3.6 enforces closure in the backend using persisted SQLite state before local inference.

## Optional assistance and learning

Give the model only the necessary statistics and approved excerpts. Feature percentiles describe unusual values, not causal contributions. Require separate fields for observations, hypotheses, missing evidence, suggested checks and source IDs. Validate source IDs against retrieved passages. Allow an empty ATT&CK mapping. A timeout or invalid response must leave manual review available.

In learning mode, record the owner's reasoning before revealing AI output or dataset labels. Hide label-bearing filenames and metadata. Compare the verdict with the dataset annotation and allow discussion of disagreement. The owner controls the final verdict.
