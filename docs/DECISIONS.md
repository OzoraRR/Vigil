# Decision register

Updated 27 December 2026. Confirmed choices reflect the owner's direction. Proposed choices are working recommendations and may be tested without treating them as permanent commitments. Open questions require evidence or an owner decision.

| ID | Status | Decision and rationale |
| --- | --- | --- |
| D01 | Confirmed | Use Vigil as the project name. Name availability has not been checked. |
| D02 | Confirmed | Give personal learning and portfolio quality equal weight. Use the thesis as a reference only. |
| D03 | Confirmed | Accept CICIDS2017 and compatible mapped flow CSV files to practice working with multiple schemas. |
| D04 | Confirmed | Use guided learning during the post-upload review. See D20 for sequencing. |
| D05 | Confirmed | Use an Enterprise SOC interface to practice evidence review and investigation workflows. |
| D06 | Confirmed | Use English for project artifacts and Indonesian for mentoring and personal learning notes. |
| D07 | Confirmed | Maintain modular Markdown shared across Codex and future assistants. Use flexible sessions under D20. |
| D08 | Proposed | Start with React, FastAPI and SQLite in one repository. Keep a modular Python backend and separate offline training. |
| D09 | Proposed | Begin with a normal-only Isolation Forest and independent calibration. Confirm the feature contract against sample files first. |
| D10 | Proposed | Run optional inference locally. Benchmark before selecting a model or adding retrieval. |
| D11 | Open | Verify names, units and definitions of the proposed 13 features. The original feature table is absent from this package. |
| D12 | Open | Choose the first additional CSV mapping and verify its semantics with a fixture. A renamed fixture tests mapping only. |
| D13 | Open | Confirm the target Linux installation, local inference budget and available development hours as work proceeds. |
| D14 | Confirmed | Select the Vigil feature set through comparative experiments. The thesis proposal supplied the number 13, which is a reference only. D11 remains open for the original feature definitions. |
| D15 | Confirmed | Use a temporal split as the primary experiment and a stratified group split as a comparison. Keep Tuesday attacks separate from benign calibration for supplementary evaluation. See D16 for grouping. See D17 for mixed groups. |
| D16 | Confirmed | Use a 120-second idle timeout for every protocol within a bidirectional 5-tuple. Start a new group only when the gap from the latest end exceeds 120 seconds. Defer protocol-specific timeouts to future experiments. See [analysis](SESSION_TIMEOUT.md). |
| D17 | Confirmed | Both experiments keep each group intact and retain individual labels. Only entirely BENIGN groups are eligible for training or calibration. Route Tuesday mixed groups to supplementary evaluation in the temporal experiment. Keep mixed groups on the evaluation side in the stratified group experiment. |
| D18 | Experimental | The [Sprint 2 run](SPRINT_2.md) used seed 42, 64 trees, five feature sets, raw and log variants, and a 1% calibration and selection budget. These are run settings pending review, not deployment policy. |
| D19 | Experimental | 21 December 2026 · The owner accepted testing above 1% FPR. The [temporal improvement run](SPRINT_2_1.md) used a provisional 2% validation ceiling across three seeds. D-hybrid remains offline pending independent evaluation. D18 remains the original baseline. |
| D20 | Confirmed | Complete implementation and verification, save locally and push the reviewed project files to the private Vigil repository, then conduct the detailed learning review in stages. Keep 31 December 2026 as the target with flexible availability. |
| D21 | Implemented | React, TypeScript, Vite, FastAPI and SQLite implement D08 for this local prototype. A deterministic synthetic Isolation Forest keeps the fixture workflow reproducible without CIC data. The D-hybrid profile requires a locally generated bundle. Optional loopback Ollama support remains unbenchmarked. |
| D22 | Confirmed | Phase 1 · The owner chose option B. Support multiple network flow formats through source adapters and a shared internal feature schema. Verify semantic equivalence and model compatibility separately for each source. |
| D23 | Confirmed | Use CICIDS-2017 alone for current Phase 1 experiments. Keep D22 as a longer-term goal. Preserve existing generic import support and defer new adapters and cross-dataset claims. |
| D24 | Confirmed direction | Phase 1 · Combine supervised classification of known CICIDS-2017 labels with anomaly detection for unusual flows. An anomaly is evidence for review. Keep D17 for the normal-only branch. The classifier needs a separate labeled training protocol. |
| D25 | Locked by owner | Option D within D24. Preserve the [approved flow](ARCHITECTURE.md#locked-detection-design) across sessions. Binary classification gates only attack-family classification. Anomaly detection runs independently on every eligible flow. Fuse both branches before investigation. No redesign or rerouting. |
| D26 | Confirmed | Exclude Infiltration and Heartbleed from all new experiments, including withheld-class evaluation. Preserve other flows, original data and historical results. |
| D27 | Confirmed | Phase 1.3 · Keep each mixed session in one partition and retain row labels. For training, use all its flows for the binary classifier, only ATTACK flows for family classification and none for anomaly detection. D17 still governs normal-only calibration. |
| D28 | Confirmed | Phase 1.3 · Preserve observed calibration frequencies within each eligible subset. Use all calibration flows for binary probabilities, ground-truth attacks for family probabilities and pure BENIGN groups for the anomaly threshold. Any oversampling is confined to training. |
| D29 | Confirmed | Report independent family evaluation on true attacks and end-to-end evaluation with predicted Stage 1 routing. |
| D30 | Locked by owner | Freeze [Phase 1 grouped split v1](PHASE1_SPLIT.md) at 60/10/15/15 for training, calibration, validation and test by session group. Preserve D15 temporal evaluation separately. |
| D31 | Experimental | [Feature selection](FEATURE_SELECTION.md) produced 40 binary, 24 family and 60 anomaly predictors. The proxy estimators, 2% per-detector cap and compactness tolerances are experiment settings. D25 and D30 remain locked. |
| D32 | Experimental | [Phase 1.6 binary gate](BINARY.md) uses boost_63 with native probabilities. Select by family macro recall minus FPR under the D31 experimental cap. Revisit transfer risk before deployment. |
| D33 | Experimental | [Phase 1.7](FAMILY.md) selects extra_32 with sigmoid by independent macro F1 after Brier selection. D29 routed evaluation exposes Botnet false alarms. |
| D34 | Experimental | [Phase 1.8](ANOMALY.md) selects PCA 32 by macro recall minus FPR under a diagnostic 2% combined cap. Keep the independent branch and defer fusion to Phase 1.9. |
| D35 | Experimental | [Phase 1.9](FUSION.md) selects combined family-specific floors with zero additional validation misses. Preserve anomaly-only review and measure both queues. |
| D36 | Confirmed scope | 23 December 2026 · Owner approved Phase 1.11 A–D. Package [ML 1.0.0](MODEL_CARD.md) locally, preserve the evaluated artifacts and report one notebook. Workbench integration and publication remain separate. |
| D37 | Confirmed direction | Phase 2.2 · Owner selected option D with restrained terminal styling, one or two accent colors, thin dividers, minimal rounding and task-relevant content. [Visual study](design/README.md) illustrates a proposal. D25 stays fixed. |
| D38 | Confirmed | Owner retained D37 and selected the VIGIL text-only wordmark. Keep spacing compact and prevent overlap across screen sizes. |
| D39 | Confirmed | Phase 2.3 · Owner selected C. Add All Flows as the third Investigations tab for manual inspection. Storage and retention are pending. D25 remains fixed. |
| D40 | Confirmed | Owner selected B and manual retention. Keep local metadata, predictions and 98 features until explicit deletion. No retained CSV copy. D39 scope unchanged. |
| D41 | Confirmed direction | Phase 3.2 · Option D includes selected flow features, ML outputs, normal reference statistics and time-bounded summaries of related flows. Revisit option E (curated retrieval) only after AI quality evaluation. D25 and D40 remain unchanged. |
| D42 | Confirmed | Phase 3.2 · Related activity option D combines exact directional matches, all same-source flows and all same-destination flows. Revisit bidirectional analysis and service statistics after AI quality evaluation. See the [matching rules](ARCHITECTURE.md#phase-32-evidence-contract). |
| D43 | Confirmed | Phase 3.2 · Owner selected option B (60, 300, 900 seconds) after the [experiment](CONTEXT_WINDOWS.md). Compare option C adding 3600 seconds at LLM quality evaluation. The original experiment control used only 60 and 900 seconds. |
| D44 | Confirmed scope | Phase 3.3 · Benchmark the 1.5B candidate only for now. Runtime selection remains open. |
| D45 | Confirmed direction | Phase 3.4 · Evaluate A–E with E built on D. Keep numeric observations under backend control. Compare model interpretation separately from deterministic rendering. See [prompt study](PROMPT_STUDY.md). |
| D46 | Confirmed | Phase 3.5 · Option E. Retry an invalid response at most once with corrective feedback, then fall back to explicit backend facts. See [six-layer validation](RESPONSE_VALIDATION.md). |
| D47 | Confirmed | Phase 3.7 · Offer local assistance on demand in a collapsed section below a permanently closed review. Keep validated leads distinct from facts-only results. Preserve the independent verdict and store no AI output. See [interface](design/AI_ASSISTANCE.md). |
| D48 | Confirmed scope | Phase 3.8 · Test privacy, untrusted inputs and preservation of ML decisions and analyst verdicts. See [evidence and limits](AI_SECURITY.md). |
| D49 | Confirmed scope | Phase 3.9 · Investigate first-pass failures and optimize evidence-grounded suggestions. Preserve D25 and D46. See [quality comparison](AI_QUALITY.md). |
| D50 | Confirmed scope | Phase 3.10 · Review the usefulness of first checks and improve weak recommendations. [Walkthrough](AI_ACCEPTANCE.md) records provisional prioritization rules and limits. Independent analyst acceptance is open. |
| D51 | Confirmed scope | Phases 4 and 5 · Verify the local portfolio build and deliver a private release under D20. [Release checks](RELEASE_CHECKS.md) separate fixture CI, private integration and pending owner review. Preserve D25 and the frozen ML evaluation. |
| D52 | Confirmed scope | Pre-Phase 6 maintenance · Strengthen CI/CD and local security. [Verification](RELEASE_CHECKS.md) covers the notebook dependency change, permission checks and independent release gates. D25 and the ML bundle remain fixed. |

## Change history

Phase 1.3 · D29 and D30 · Owner selected dual evaluation and option A after the seed 42 preview. The permanent split reproduces the preview. D25 stays fixed.

Phase 1.3 · D28 · Owner selected B to avoid imposing training class proportions on calibration. Deployment prevalence remains unverified. No training resampling method selected.

Phase 1.3 · D27 · The owner selected option C to preserve labels and normal-only training purity. The split ratios remain provisional.

Phase 1.2 · D26 · Owner chose option C. The active scope covers twelve attack labels and six families. See LABEL_AUDIT.md.

Phase 1 · D25 · Owner selected hierarchical supervised classification and froze the project architecture. D23 and D24 remain in force. Model parameters and fusion thresholds require evaluation within this fixed flow.

Phase 1 · D24 · The owner chose option E to exploit known labels while retaining anomaly sensitivity. D23 remains in force. Split design and alert fusion are pending experiments.

Phase 1 · D23 · The owner narrowed the current dataset scope. D22 remains a design direction. See ROADMAP.md and PROGRESS.md.

Phase 1 · D22 · Owner confirmed source independence to avoid coupling Vigil to one export format. Extends D03. The next source and field definitions remain open under D12. See PROGRESS.md.

21 December 2026 · D20 · Owner revised D04 and D07 because fixed daily availability is no longer feasible. Updated PROJECT_BASELINE.md, ROADMAP.md and PROGRESS.md. Technical checks remain part of delivery.

When a decision changes, append a dated entry with its ID, previous status, new status, reason, evidence, owner confirmation when applicable and affected documents. Preserve the earlier rationale. Reconcile conflicting documents before continuing dependent work.

20 December 2026 · D14 · Proposed option B → Confirmed by the owner. Two candidates were deferred only because of the provisional cap. Compare performance before choosing a feature count. The notebook shortlist has not been matched to the thesis table. Affected: DECISIONS.md, PROGRESS.md and the eventual Sprint 2 notebook revision.

20 December 2026 · D15 · Proposed → Confirmed by the owner. Compare generalization across time and across groups. Each attack label occurs on only one named capture day, so aggregate recall may reflect class composition. Affected: DECISIONS.md and PROGRESS.md.

20 December 2026 · D16 · Proposed option A → Confirmed by the owner. A common baseline is reproducible and limits additional UDP merges compared with 180 seconds. Evidence and precision limitations are recorded in SESSION_TIMEOUT.md. Updated PROGRESS.md.

20 December 2026 · D17 · Proposed option C → Confirmed by the owner for both experiments. Preserve observations and prevent group overlap while keeping training and calibration benign. Evidence: 1,599 Tuesday mixed groups in SESSION_TIMEOUT.md. Updated PROGRESS.md.
