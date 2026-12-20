# Decision register

Updated 21 December 2026. Confirmed choices reflect the owner's direction. Proposed choices are working recommendations and may be tested without treating them as permanent commitments. Open questions require evidence or an owner decision.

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

## Change history

21 December 2026 · D20 · Owner revised D04 and D07 because fixed daily availability is no longer feasible. Updated PROJECT_BASELINE.md, ROADMAP.md and PROGRESS.md. Technical checks remain part of delivery.

When a decision changes, append a dated entry with its ID, previous status, new status, reason, evidence, owner confirmation when applicable and affected documents. Preserve the earlier rationale. Reconcile conflicting documents before continuing dependent work.

20 December 2026 · D14 · Proposed option B → Confirmed by the owner. Two candidates were deferred only because of the provisional cap. Compare performance before choosing a feature count. The notebook shortlist has not been matched to the thesis table. Affected: DECISIONS.md, PROGRESS.md and the eventual Sprint 2 notebook revision.

20 December 2026 · D15 · Proposed → Confirmed by the owner. Compare generalization across time and across groups. Each attack label occurs on only one named capture day, so aggregate recall may reflect class composition. Affected: DECISIONS.md and PROGRESS.md.

20 December 2026 · D16 · Proposed option A → Confirmed by the owner. A common baseline is reproducible and limits additional UDP merges compared with 180 seconds. Evidence and precision limitations are recorded in SESSION_TIMEOUT.md. Updated PROGRESS.md.

20 December 2026 · D17 · Proposed option C → Confirmed by the owner for both experiments. Preserve observations and prevent group overlap while keeping training and calibration benign. Evidence: 1,599 Tuesday mixed groups in SESSION_TIMEOUT.md. Updated PROGRESS.md.
