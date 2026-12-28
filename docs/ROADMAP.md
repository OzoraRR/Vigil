# Development roadmap

Target · 31 December 2026 · Asia/Jakarta · [D20](DECISIONS.md)

Work in order as time permits. Record verified results, blockers and the next executable step in [progress](PROGRESS.md) after each session. Keep technical review and tests throughout delivery. Defer guided exercises until after upload.

## Phases 4 and 5 · Portfolio verification and private delivery

Pre-Phase 6 maintenance covers automated security gates, storage permissions and notebook verification in application 1.0.1. [Release checks](RELEASE_CHECKS.md) record the local and fixture results. [Private releases](https://github.com/OzoraRR/Vigil/releases) record publication. Phase 6 starts with the owner tracing one synthetic alert from import through closure and explaining one inconclusive decision.

## Phase 3 · AI integration

[Scope decision D41](DECISIONS.md) recorded. The [evidence contract](ARCHITECTURE.md#phase-32-evidence-contract) is implemented. [Related groups D42](DECISIONS.md) confirmed. [Window benchmark](CONTEXT_WINDOWS.md) completed on validation. [Local runtime benchmark](LOCAL_LLM.md) completed on one model under D44. [Phase 3.4 prompt comparison](PROMPT_STUDY.md) completed on synthetic cases. [Phase 3.5 validation](RESPONSE_VALIDATION.md) tested offline. [Phase 3.6 backend](ASSISTANCE_API.md) verified on the local validation import. [Phase 3.7 interface](design/AI_ASSISTANCE.md) verified in Chromium. [Phase 3.8 security and privacy](AI_SECURITY.md) tested on the local ML workflow. [Phase 3.9 quality evaluation](AI_QUALITY.md) compared eligible choices, first attempts, retries and D43 windows. [Phase 3.10 technical acceptance](AI_ACCEPTANCE.md) passed in a simulated analyst walkthrough. Independent human ratings remain open. Retrieval remains deferred.

## Phase 2 · UI/UX

[Design system](design/SYSTEM.md) available in isolation. [Connected Phase 2.5 prototype](design/PROTOTYPE.md) verified with synthetic data. [Phase 2.6 live integration](LIVE.md) verified locally. [Phase 2.7 Overview](LIVE.md#phase-27--overview) verified locally. [Phase 2.8 dataset import and management](LIVE.md#phase-28--dataset-import-and-management) verified locally. [Phase 2.9 alert queues](LIVE.md#phase-29--alert-queues) verified locally. [Phase 2.10 investigation workspace](LIVE.md#phase-210--investigation-workspace) verified locally. [Phase 2.11 model intelligence](LIVE.md#phase-211--model-intelligence) verified locally. [Phase 2.12 responsive design and accessibility](design/ACCESSIBILITY.md) verified in Chromium. [Phase 2.13 usability walkthroughs](design/USABILITY.md) passed in Chromium. Human observation remains open.

## Phase 1 refinement · CICIDS-2017 only

[Phase 1.4 and 1.5 feature sets](FEATURE_SELECTION.md) are selected for development. [Phase 1.6 binary gate](BINARY.md) selected. [Phase 1.7 family classification](FAMILY.md) evaluated under D29. [Phase 1.8 anomaly optimization](ANOMALY.md) evaluated. [Phase 1.9 decision fusion](FUSION.md) selected. [Phase 1.10 evaluation](EVALUATION.md) recorded. Test has been used. [Phase 1.11 A–D](MODEL_AUDIT.md) verified locally.

[Phase 1.3 grouped partitions](PHASE1_SPLIT.md) are locked under D30. Phase 1.4 uses these files for feature engineering.

Exclude Infiltration and Heartbleed throughout all new experiments under D26. Follow [D23 and D25](DECISIONS.md). Keep the [architecture fixed](ARCHITECTURE.md#locked-detection-design). Evaluate the supervised stages on session-disjoint labeled partitions and measure joint errors on common evaluation rows. Retain D-hybrid and previous-minute context as controls. Compare feature groups on the same temporal split using macro recall, per-class recall, false positives and runtime. Defer sub-minute experiments due to [timestamp precision](WINDOW_BENCHMARK.md). Keep Friday as historical replay. Independent cross-source evaluation remains open.

## Delivery sequence

21 December · A local implementation now covers the investigation path. See [progress](PROGRESS.md) for checks and limitations. Optional live model benchmarking requires an installed runtime. The guided review remains scheduled after upload.

| Milestone | Evidence required |
| --- | --- |
| 1 · Alert evidence and persistence | Trace an alert to source, score, threshold, model and normal reference. Retrieve the alert, note and verdict after restart through the local API. |
| 2 · Analyst workflow | Import a safe sample, inspect accepted and rejected rows, open a queued alert, examine evidence, save a reasoned verdict and retain filters. Repeat with AI unavailable. |
| 3 · Assistance and independent review | Benchmark local inference before choosing a runtime. Test structured output, malformed responses and offline fallback. Clearly label simulation. Verify label and assistance hiding in independent mode. |
| 4 · Portfolio verification | Run fixture CI without private data, rehearse setup and investigation from a clean checkout, capture a safe screenshot and short demo, document architecture, results, limitations and any unverified features in English. |
| 5 · Save and upload | Review staged files for sensitive data, generated models and credentials. Commit locally, verify private destination, push to OzoraRR/Vigil and confirm the remote commit. |
| 6 · Guided review | Trace one alert end to end. Then revisit ingestion, splits, model and errors, persistence, interface and assistance in small sessions. Record the owner walkthrough before claiming portfolio readiness. |

Keep the manual workflow usable throughout. Report any gaps explicitly. Historical Friday FPR exceeded the experimental limit. Preserve the offline prototype label pending independent evidence.

## Sprint 2 evidence

21 December · [Temporal improvement](SPRINT_2_1.md) completed offline. Historical FPR remains above budget. Independent evaluation is pending.

The offline checks for 20–22 December ran on 20 December. See [results](SPRINT_2.md). The implementation produced traceable alerts, but neither held-out test met the FPR budget. The owner walkthrough and detection-quality improvements remain open. The original schedule is retained below for reference.

## Archived daily plan · superseded by D20

### Working demo by 25 December

| Date | Owner exercise | Evidence of completion |
| --- | --- | --- |
| 17 Dec | Set up the repository and inspect a small CSV | A clean setup runs one fixture test. Explain how the environment is isolated. |
| 18 Dec | Define the first feature contract and write a CICIDS2017 adapter | Valid rows pass. Missing fields and invalid values produce clear errors. |
| 19 Dec | Build explicit generic CSV mapping | Equivalent values in different units normalize identically. Unknown units fail. |
| 20 Dec | Split data and implement preprocessing | Tests prove split disjointness and training-only imputation. |
| 21 Dec | Train and calibrate a baseline model | Reloaded scores match. Test equality at the threshold and calculate one metric manually. |
| 22 Dec | Create alerts and add reference percentiles | Trace one alert to the source row. Explain why unusual values alone cannot confirm an attack. |
| 23 Dec | Expose alert list and detail through the API | A fixture test reads an alert, saves a note and retrieves it after a restart. |
| 24 Dec | Build the alert queue and investigation panel | Open an alert, inspect evidence and return without losing filters. |
| 25 Dec | Run a complete manual review and fix integration issues | Import a sample, inspect one alert and save a verdict. Repeat with AI unavailable. |

### Portfolio release candidate by 31 December

| Date | Owner exercise | Evidence of completion |
| --- | --- | --- |
| 26 Dec | Benchmark local inference | Record resource use and quality. Decide whether live AI fits the device. |
| 27 Dec | Add optional structured triage | Demonstrate valid output, malformed output and offline fallback. Clearly label simulation. |
| 28 Dec | Practice independent review | Hide labels and assistance until a verdict is saved. Test for label leakage. |
| 29 Dec | Package a safe demo and automated checks | Run fixture tests in CI without private data. Review staged files for sensitive content. |
| 30 Dec | Write the English README and document results | Include a screenshot, architecture, setup, sample review, measured results and limitations. |
| 31 Dec | Rehearse from a clean checkout | Record a short demo and list remaining gaps before choosing a release label. |
