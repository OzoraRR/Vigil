# Current progress

## Pre-Phase 6 | CI/CD and security maintenance · 2026-12-28

[D52](DECISIONS.md) · [Checks and commands](RELEASE_CHECKS.md) · [GitHub verification](https://github.com/OzoraRR/Vigil/actions/runs/52270829558) · [Private patch release](https://github.com/OzoraRR/Vigil/releases/tag/v1.0.1)

Updated checks.yml, the release guard, notebook charts and dependency locks, HTTP body and browser controls, flow file permissions, tests and release guides. App 1.0.1 keeps the frozen ML 1.0.0 bundle. Local tests passed 252/252. A clean clone passed 241 and skipped 11 private tests. Notebook execution verified 13 SVG charts, the Python and frontend audits reported no known findings and the release guard rejected an old version tag. Chromium repeated 423 layouts, 36 AI panel checks, keyboard and touch, local Qwen and validation parity on 425,311 rows. Existing SQLite and Parquet contents retained their original checksums after permission changes. The first scheduled weekly run, external generalization and independent analyst ratings remain unverified. Next exercise is to explain why an incorrect tag must fail even if the application tests pass, then trace a synthetic case through closure.

## Phases 4 and 5 | Engineering and private release checks · 2026-12-28

D51 recorded. [Acceptance evidence and commands](RELEASE_CHECKS.md) cover workbench input and artifact checks, live queue improvements, optional notebook dependencies, fixture CI, release automation and a clean checkout. [Engineering CI](https://github.com/OzoraRR/Vigil/actions/runs/52268704000) passed on b92f41e. Local checks passed with 240 tests on the provisioned checkout and 229 passed plus 11 private skips in isolation. Validation import matched all three queue counts. See [security limits](../SECURITY.md), [synthetic demo](investigation.webm) and [release notes](../RELEASE.md). The [private release record](https://github.com/OzoraRR/Vigil/releases/tag/v1.0.0) and workflow history track publication separately. The optional notebook group has an unresolved Pillow advisory. External generalization and independent analyst acceptance remain open. Next exercise is to trace a synthetic anomaly to the model threshold, justify a verdict and compare it with post-closure guidance.

## Phase 3.10 | Final AI review and technical acceptance · 2026-12-28

D50 recorded. [Walkthrough, limits and reports](AI_ACCEPTANCE.md) cover two 15-case validation sets, 12 synthetic scenarios and a separate API replay. Updated vigil/advice.py and scripts/ai_quality.py, ai_acceptance.py and assistance_e2e.py, added tests/test_ai_acceptance.py and refreshed the synthetic preview, interface and API guides and roadmap. First-check agreement with a retrospective rubric improved from 24/30 to 30/30 and 10/12 to 12/12. Five validation cases returned facts only and 23 of 25 supported leads had one option. ML and closed reviews remained unchanged. Local Qwen, production build, 36 panel layouts with axe and 222 pytest tests passed with the existing Starlette warning. No grouped test access or human ratings. Next exercise is to compare a repeat check with a source-process check on unseen examples before claiming analyst benefit. Next delivery milestone is portfolio verification including fixture CI and clean setup.

## Phase 3.9 | Quality evaluation · 2026-12-27

D49 recorded. See [findings and reproduction](AI_QUALITY.md), quality_comparison.json and quality_e2e.json. Updated vigil/advice.py, live.py, web/assistance.tsx, scripts/ai_quality.py, assistance_e2e.py, assistance_ui.py, tests/test_advice.py, the roadmap, API and interface guides and synthetic preview. Replayed all 14 first-pass rejections as unsupported transfer claims at or below P95. Removing only the example raised first-pass validity to 6/15. Complete evidence-based choices produced 13/15 immediate leads and two abstentions, plus 14/15 and one abstention on disjoint additional IDs. Zero retries across both optimized sets. Keep D43 live windows. The API replay verified unchanged SQLite and Parquet. Production build, Ruff, 206 pytest checks with the existing Starlette warning, 36 panel layouts with axe and the real Qwen browser check passed. Restarted the local launcher and verified user store digests. No grouped test run or human usefulness study. Next exercise is to compare the chosen check with an alternative on multi-option cases, starting with the sustained synthetic probe.

## Phase 3.8 | AI security and privacy · 2026-12-27

D48 and [security report](AI_SECURITY.md) recorded. Updated vigil/workbench.py, live.py, flow_context.py and ollama.py, scripts/local_llm.py, assistance_e2e.py, assistance_ui.py, accessibility.py, live_demo.py and tests/test_assistance_api.py. Restricted browser requests, file permissions and child environment. Added query-only catalog access, policy consistency checks and runtime envelope validation. Updated the roadmap and API guide. The original browser test assumed empty storage despite existing navigation state. Comparing before and after confirmed no changes. Adapted browser checks to run under CSP. 198 pytest checks passed with one existing Starlette warning. Ruff passed. Chromium passed 36 panel and 423 general layouts with axe enabled, keyboard, emulated touch, live walkthrough and local Qwen. The validation run covered 15 cases, 29 generations and 45 windows. Both stores remained unchanged. File digests also matched across the local service restart. No host-wide traffic audit or grouped test run. Next exercise is to evaluate whether a validated suggestion helps an analyst and compare first-pass and retry outcomes.

## Phase 3.7 | Closed-case assistance · 2026-12-27

D47 recorded. Integrated web/assistance.tsx in web/live.tsx with responsive styling in web/live.css. Added scripts/assistance_ui.py and extended scripts/live_demo.py. Updated the [interface guide and synthetic previews](design/AI_ASSISTANCE.md), API, live guide, README and roadmap. Production build and Ruff passed. 188 pytest checks passed with one existing Starlette warning. Chromium passed 36 assistance layouts and four axe scans after fixing the narrow caption, plus 423 general layout checks with axe enabled, keyboard and emulated touch. Real local Qwen selected a validated lead on the synthetic sample in one attempt. The separate 425,311-row CICIDS validation walkthrough displayed facts for one closed case and passed deletion checks. No grouped test run. Physical devices, manual screen readers and analyst usefulness remain unverified. Next exercise for Phase 3.8 is to trace which fields can reach the local model and verify that notes and annotations stay excluded across retries.

## Phase 3.6 | Local backend and CICIDS validation

[API and reproduction](ASSISTANCE_API.md) and [aggregate results](assistance_e2e.json). Updated vigil/live.py, workbench.py and advice.py, added flow_context.py and ollama.py, shared the runtime client with earlier scripts. Added scripts/assisted_workbench.py, packet_reference.py, assistance_e2e.py and tests/test_assistance_api.py. The frozen validation import passed with 425,311 rows. All 45 sampled window summaries matched. Of 15 closed cases, one passed immediately, 12 recovered on guided retry and two received factual fallback. No test partition access or saved AI output. 188 pytest checks passed with an existing Starlette warning. The synthetic live UI walkthrough passed. Next exercise for Phase 3.7 is to show a validated lead and a fallback distinctly while preserving the verdict and queue state. Investigate first-pass rejection and usefulness in quality review.

## Phase 3.5 | Validation and bounded recovery

D46 recorded. Added vigil/advice.py, scripts/validation_study.py, tests/test_advice.py and [results](RESPONSE_VALIDATION.md) with validation_results.json. Updated the architecture, roadmap and Phase 3.4 fixture caveat. Seven identical cases yielded three first-pass selections and four successful guided retries. Two additional no-match probes fell back. Invalid overlap was rejected before prompting and the corrected variant tested separately. Replayed both runs locally. 181 tests passed with one existing Starlette warning. No live route or changes to model decisions. Next exercise is to distinguish verified evidence from a plausible suggestion and enforce closure from persisted review state in Phase 3.6.

## Phase 3.4 | Prompt engineering

D45 recorded in DECISIONS.md and ARCHITECTURE.md. See [comparison](PROMPT_STUDY.md), prompt_review.json, scripts/prompt_study.py and tests/test_prompt_study.py. Tested six arms on eight synthetic scenarios under Ollama four threads. E had 3/8 evidence errors versus 7/8 for the fresh control. Its backend observations were accurate but both missing fields omitted partial history. Two responses across B and D were truncated. 143 pytest checks passed with the existing Starlette warning. No live changes. Next exercise for Phase 3.5 is to reject unsupported claims and distinguish a zero count from unavailable history.

## Phase 3.3 | Local runtime benchmark

D43 and D44 recorded. Added scripts/local_llm.py, tests/test_local_llm.py and [benchmark protocol](LOCAL_LLM.md). Both isolated CPU runtimes passed plumbing checks at four and eight threads using a tiny fixture. 126 tests passed with the existing Starlette warning. Verified Qwen 1.5B Q4_K_M and measured four configurations on synthetic cases. See docs/local_llm_results.json. Ollama four threads is the proposed development setting. All 24 warm answers parsed but 14 of 16 burst and sustained observations confused flows with packets. No live integration. Next exercise is to compare one answer with the measured flow and packet counts and test explicit units in Phase 3.4.

## Phase 3.2 | Time window experiment

[Study and limitations](CONTEXT_WINDOWS.md) with aggregate context_windows.json, scripts/context_windows.py and tests/test_context_windows.py. Compared 31 timing combinations on the validation import. The proposed 1, 5 and 15 minute summary reduced queue reconstruction error by 53.1% versus B. Adding an hour gave the lowest error. No production changes or test split access. 124 tests passed with one existing Starlette warning. Next compare short and long summaries in a local runtime benchmark and check whether the extra hour changes supported observations.

## Phase 3.2 | Related activity groups

D42 recorded in DECISIONS.md, ARCHITECTURE.md and ROADMAP.md. Verified the synthetic four-flow example using set membership. This supersedes the earlier pending grouping proposal. No runtime changes. Next compare burst and sustained activity across candidate windows and check history coverage.

## Phase 3.2 | Evidence scope

GitHub main verified at 0cb0841 through Phase 2.13. Recorded D41 in DECISIONS.md and linked the design in ROADMAP.md and ARCHITECTURE.md. Checked vigil/live.py for local timestamps and endpoint metadata. Grouping and windows are proposals. No aggregation, inference or new data retention implemented. Next exercise is to distinguish repeated flows from failed authentication attempts and choose the scope of related activity.

## Phase 3.1 | AI integration audit and proposed sequence

Reviewed vigil/workbench.py, vigil/live.py, web/live.tsx and the [locked design](ARCHITECTURE.md#locked-detection-design). The legacy advice endpoint supports simulation and optional loopback generation. Its observed/median/P95 input does not describe the live ML evidence. The live workspace locks the verdict at closure and has no active AI endpoint. Follow the independent review lock from D25 and LIVE.md over the early provisional-verdict example in PROJECT_BASELINE.md. No runtime selected or installed in this audit.

Proposed next steps, pending review, are to define a minimal evidence contract, benchmark local candidates on synthetic cases, validate structured responses and source references, enforce closure in the live API, integrate an optional closed-case panel and test failure handling and quality. Preserve manual operation, omit labels even after closure and keep generated content separate from analyst records. No storage or API changes made.

Existing workbench and live suites passed 22 tests with one Starlette warning. No real LLM inference tested. Next exercise is to separate a measured deviation from a hypothesis and identify the missing evidence for a synthetic flow.

## Phase 2.13 | Usability walkthroughs

[Task results and reproduction](design/USABILITY.md) cover keyboard, emulated touch and local validation. Updated web/live.tsx and web/system.tsx for row activation, post-save focus and whitespace feedback. Added scripts/usability.py and extended scripts/live_demo.py through a persisted validation verdict. Updated LIVE.md and ROADMAP.md. Detection, storage and retention contracts unchanged.

First anomaly to notes fell from 28 to 3 Tabs after Enter. Production build, both input paths, component, prototype, legacy and live checks passed. Validation matched all 425,311 flows and one temporary closed review was verified before import deletion. 122 pytest checks passed. Chromium passed 423 layout checks with axe-core enabled. Scoped Ruff and Prettier passed. Existing Starlette and Lucide warnings remain. No test split rescore or participant study. Next exercise is to observe a first-time reviewer finding a saved case without prompts and record any confusion about permanent closure.

## Phase 2.12 | Responsive design and accessibility

Updated the live workspace, shared controls, detection and model panels, and archived UI in web/. Added scripts/accessibility.py with the disposable server shared by scripts/live_demo.py. See the [keyboard and layout guide](design/ACCESSIBILITY.md), screenshots, LIVE.md and ROADMAP.md. D25 and D37–D40 unchanged.

Initial checks caught overflow at enlarged text sizes, a feature list unreachable by keyboard and a forced-colors contrast issue. After fixes, Chromium passed 423 layout checks and axe-core 4.10.3 reported no violations under the selected rule tags in 18 states. Keyboard checks include focus restoration, dialog cancellation and queue navigation. 122 pytest checks passed. Build, component, prototype, legacy and live walkthroughs passed including 425,311 validation flows. Existing Starlette and Lucide warnings remain. Scoped Ruff, Prettier and diff checks passed. No test split rescore. Other engines, actual browser zoom, assistive technology and physical touch use remain unverified. Next exercise for Phase 2.13: observe a user reviewing a flow using only the keyboard and record navigation barriers.


## Phase 2.11 | Model intelligence

Phase 2.10 checkpoint f18b44c verified on private GitHub main with passing GitHub Actions. Added web/intelligence.tsx, linked it from web/live.tsx and web/detection.tsx, styled web/live.css and expanded scripts/live_demo.py. See [guide and synthetic screenshots](LIVE.md#phase-211--model-intelligence) and ROADMAP.md. The UI uses the frozen evaluation report. D25, model weights, thresholds, label isolation and retention remain unchanged.

122 pytest checks passed with the existing Starlette warning. TypeScript and Vite build passed with Lucide warnings. Scoped Ruff, Prettier and legacy browser checks passed. Corrected a test selector that matched both DoS and DDoS. Chromium matched both benchmark splits and all six families at the displayed precision, checked four widths, Escape and draft preservation. The first private replay could not find the archive in Downloads. After setting VIGIL_CSV_ZIP to the relocated checksum-matched ZIP, the 425,311-flow validation walkthrough passed. No test rescore or cross-browser audit. Next exercise for Phase 2.12: verify keyboard focus, zoom and reading order in the benchmark and investigation dialogs.


## Phase 2.10 | Investigation workspace

Updated vigil/pipeline.py, vigil/live.py, web/live.tsx, web/live.css and web/detection.tsx. Added reason-specific guidance, score margins, applicable fusion checks, feature units and verified PCA contributions. Improved note conflict handling, pending verdicts, permanent closure confirmation and navigation after closure. D25 and D40 unchanged. See [guide and synthetic screenshots](LIVE.md#phase-210--investigation-workspace) and ROADMAP.md.

Tests in tests/test_live.py and scripts/live_demo.py cover review isolation, invalid verdicts, stale edits, annotation gating, cancellation, immutable closure and reopening the saved view. 122 pytest checks passed with the existing Starlette warning. TypeScript and Vite build passed with existing Lucide warnings. Ruff, Prettier, diff, legacy and live Chromium checks passed. Verified all five decision paths across synthetic and validation data. The 425,311-flow validation import matched the reference totals. Expanded mobile evidence fit at 320, 390 and 768 px. No test split rescore, AI calls or other browser engine checks. Next exercise for Phase 2.11: explain why the largest PCA contribution alone cannot establish an attack.


## Phase 2.9 | Alert queues

Updated vigil/live.py, web/live.tsx, live.css, system.tsx, tests/test_live.py, scripts/live_demo.py, [queue guide and synthetic screenshots](LIVE.md#phase-29--alert-queues) and ROADMAP.md. Added review status, queue totals, exact endpoint search, reason and protocol filters, optional Open first ordering and view restoration. Restricted family filtering to final alerts. D25 and D39 remain unchanged. Priority is neutral under ARCHITECTURE.md.

121 pytest checks passed with the existing Starlette warning. Build passed with existing Lucide warnings. Fixed a 320 px layout regression caught during development. Live Chromium verified six widths, empty results, queue state, advancing after closure and 425,311 validation flows including second-page ordering and exact ID lookup. Legacy browser and standalone prototype checks passed. No test split rescore. Other browser engines and multi-user edits remain untested. Next exercise for Phase 2.10: follow an anomaly from the queue, compare its PCA score with the cutoff and verify independent review before revealing its annotation.


## Phase 2.8 | Dataset import and management

Updated vigil/live.py, web/live.tsx, live.css, tests/test_live.py, scripts/live_demo.py, [local guide and synthetic screenshots](LIVE.md#phase-28--dataset-import-and-management) and ROADMAP.md. Added CSV structure checks and bounded row diagnostics, review before execution, active dataset and storage status, missing-file handling and deletion recovery messages. D25 and D40 unchanged.

120 pytest checks passed including simulated disk and deletion permission failures. Existing Starlette warning. TypeScript and Vite build passed with Lucide warnings. Scoped Ruff and Prettier passed. Legacy and live Chromium walks passed including failed preflight, switching datasets, draft and closure persistence, deletion cancellation and six widths. API and Chromium both matched frozen validation counts for 425,311 flows (83,819 alerts, 6,245 anomaly reviews, 335,247 unflagged). Browser deletion preserved the temporary CSV. No test split rescore. Forced power loss and other browser engines remain untested. Next exercise for Phase 2.9: follow a family-filtered alert into the queue and check status and sort behavior after closing it.


## Phase 2.7 | Dashboard implementation

Updated web/live.tsx, live.css, scripts/live_demo.py, [Overview guide and synthetic screenshots](LIVE.md#phase-27--overview) and ROADMAP.md under D25 and D37–D40. Hour and queue links now match the displayed counts. Corrected truncated hour labels in Investigations. No change to inference or retention.

TypeScript and Vite build passed with existing Lucide warnings. 106 pytest checks passed with one Starlette warning. Both Chromium walkthroughs passed. The live walkthrough verified totals, hourly links, family filtering and manual closure with real inference on 150 synthetic flows. Checked horizontal fit at 320, 390, 768, 1024, 1090 and 1280 px with the sample and a simulated 97-hour summary. Scoped Ruff passed after replacing two dict constructors. Full dataset browser performance and other engines remain untested. Next exercise for Phase 2.8: verify that a failed CSV preflight preserves the active import and its investigation progress.

## Phase 2.6 | ML workbench integration

D25 and D40 applied in vigil/live.py, workbench.py, pipeline.py, web/live.tsx and live.css. Added legacy build entry and [local API guide](LIVE.md), tests/test_live.py, scripts/live_demo.py and scripts/verify_live.py. Validation API matched all three totals for 425,311 flows and wrote 38,504,040 bytes in temporary storage. No test rescore. 106 tests passed with existing Starlette warning. Both browser checks and frontend build passed with existing Lucide warnings. Local only. Full-browser load, live AI and fault-injection remain untested. Next exercise: trace open work versus detection totals after a manual review in Overview.

## Phase 2.5 | Connected prototype

[Wireframes and walkthrough](design/PROTOTYPE.md). Added web/prototype.html, prototype.tsx, prototype.css, scenario.ts, wizard.tsx, columns.json, export-prototype.mjs and scripts/prototype.py. Chromium passed both local Vite and self-contained builds after correcting a test that assumed the Closed filter would reset. Checked 72 page/width/font combinations for horizontal overflow. TypeScript, build, scoped Ruff and diff checks passed with existing Lucide bundler warnings. Synthetic session only, no production API, persistence or AI. Next exercise: compare model output with the proposed API for an anomaly-only flow before Phase 2.6.

## Phase 2.4 | Component library

D40 confirmed option B and manual retention. Added web/system.tsx, system.css, components.html, components.tsx, scripts/components.py and [design system](design/SYSTEM.md). Chromium checks passed after correcting narrow hidden header geometry. Tested synthetic draft isolation, empty filters, manual start, cancellation and closure plus 33 viewport/font combinations. Build passed with lucide-react warnings. No production integration or persistence. Next exercise: test whether a closed case should stay visible or advance to the next open case in Phase 2.5.

## Phase 2.3 | All Flows capacity

D39 confirmed tab placement. Updated INFORMATION_ARCHITECTURE.md and added scripts/flow_capacity.py. Two temporary validation measurements agreed on compressed sizes. Scoped Ruff and diff checks passed. No persistent flow store or runtime change. Next exercise: choose whether evidence must survive source removal and define retention before integration.

## Phase 2.3 | Information architecture proposal

Added [navigation and page content](INFORMATION_ARCHITECTURE.md) for owner review. Compared the static header with inference fields and the review lock. No runtime changes or browser tests. Next exercise: trace a PCA-only case through Open, saved draft and Closed. Confirm the page structure before implementation.

## Phase 2.2 | Wordmark and spacing

D38. Updated docs/design/investigation.html, desktop and mobile PNG previews and design notes. Chromium checked 11 widths from 320 to 1920 px at 100%, 150% and 200% root font sizes including long endpoint text. No page overflow or tested sibling collisions. Static study only. Next exercise: identify which fields must stay visible in a narrow queue.

## Phase 2.2 | Visual direction

D37 recorded. Added docs/design/README.md, investigation.html and investigation.png. Inspected a static Chromium render at 1280 px wide with synthetic content. No interaction, accessibility or mobile validation. No application changes. Next exercise: identify essential fields for attack and review-only flows before fixing navigation.

## Phase 2.1 | UI and UX audit

[Audit and reproduction](UI_UX_AUDIT.md). D05 and D25 preserved. Frontend build passed with lucide-react directive warnings. Extended synthetic Chromium walkthrough passed the original assertions and reproduced lost drafts and an out-of-filter active detail. No runtime changes, live AI or large queue test. Next exercise: sketch the two queue types and safe review transitions.

## Phase 1.11 A–D | Offline ML 1.0.0 · 23 December 2026

D36. Added vigil/bundle.py, pipeline.py, benchmark.py, tests/test_pipeline.py and [audit](MODEL_AUDIT.md), [model card](MODEL_CARD.md), [reproduction](REPRODUCIBILITY.md) and linked evidence. Updated the single notebook in place. Partition verification passed, all 425,311 validation decisions matched, 104 tests passed (existing Starlette deprecation), scoped Ruff and diff checks passed. Notebook executed all 29 cells locally with a kernel TCP encryption warning. Outputs cleared. No test rescore, app migration or publication. Next exercise: distinguish attack alerts from review-only cases in the UI while retaining the analyst lock.

## Phase 1.10 | Frozen benchmark

Added vigil/end_to_end.py, tests/test_end_to_end.py, shared partition_tables in phase_features.py and [evaluation](EVALUATION.md) with evaluation_lock.json and evaluation_results.json. Corrected a validation manifest key error before test scoring. Validation replay matched D35. Test used once, no tuning. Fusion lost nine true alerts, PCA surfaced two gate misses, 17 attacks missed overall. Checked matrix and queue totals. 101 tests passed with one existing Starlette warning. Scoped Ruff and diff checks passed. No app changes or publishing. Next exercise for Phase 1.11: document why aggregate recall hides Botnet losses and retain this benchmark unchanged.

## Phase 1.9 | Decision fusion · 22 December 2026

Added vigil/fusion.py, tests/test_fusion.py and [D35 results](FUSION.md) with fusion_results.json. Saved policy replay matched validation metrics. 99 tests passed with one existing Starlette warning. Scoped Ruff and diff checks passed. No test access, publishing or app integration. 373 benign attack alerts plus 6,245 anomaly reviews remain. Next exercise: score the frozen pipeline once and compare queue burden with attack recall.

## Phase 1.8 | Anomaly optimization · 22 December 2026

Added vigil/anomaly.py, tests/test_anomaly.py and [results](ANOMALY.md) with anomaly_results.json. D34 covers 169 operating points. Reload matched 425,311 decisions. 97 tests passed with one existing Starlette warning. Scoped Ruff and diff checks passed. No test access, deployment or publishing. PCA recovered zero misses. K-Means recovered one with 2,768 additional false positives. Next exercise: compare fusion to the gate alone at matched false alarm budgets.

## Phase 1.7 | Attack family classifier · 22 December 2026

Added vigil/family.py, tests/test_family.py and [results](FAMILY.md) with family_results.json. D33 follows eight fits and three probability options each. Reload matched all 84,012 routed decisions. 94 tests passed with one existing Starlette warning. Scoped Ruff and diff checks passed. No test partition access, app changes or publishing. Botnet precision remains 51.69% after routing. Next exercise for Phase 1.8: count extra attacks recovered and extra false alarms from the independent detector.

## Phase 1.6 | Binary classifier · 22 December 2026

Added vigil/binary.py, tests/test_binary.py and [validation evidence](BINARY.md) with binary_results.json under D32. Six fits and three probability options each. Reloaded gate matched all 425,311 validation decisions. 92 tests passed with one existing Starlette warning. Scoped Ruff and diff checks passed. No test partition access, app integration or publishing. Topology sensitivity remains high. Next exercise for Phase 1.7: explain why three Stage 1 misses must count in end-to-end family evaluation.

## Phase 1.4–1.5 | Development feature selection

[Evidence](FEATURE_SELECTION.md) and [ordered lists](feature_sets.json). Added vigil/phase_features.py, selection.py, confirm.py, feature_report.py, selected.py and tests/test_phase_features.py. All five feature table row orders matched their locked inputs. Confirmed 36 candidates across three seeds after 43 screening fits. Verified finite validation matrices with 40, 24 and 60 columns. No test evaluation, deployment change or notebook duplication. Binary scope sensitivity and zero incremental anomaly recovery at seed 42 remain concerns. Next exercise: explain why similar capture conditions can inflate validation performance, then compare Phase 1.6 classifiers under fixed features.

## Phase 1.3 | Grouped split frozen

[Split v1](PHASE1_SPLIT.md) · Added vigil/partition.py and tests/test_partition.py. Verified all four local files against the preview, compared every row hash with the source, checked zero session and fingerprint overlap, and repeated verification without modifying outputs. 80 tests passed with one existing test-client deprecation warning. No training or publishing. Next exercise: identify which feature statistics must be fitted on training alone and build causal context separately per fold.

## Phase 1.3 | Calibration eligibility

[D28](DECISIONS.md) preserves observed frequencies. Reproduced the split preview with 283,251 binary, 55,896 family and 223,392 anomaly calibration flows. No cross-partition group or fingerprint overlap. Counts remain provisional. Next exercise: distinguish true labels for calibration from Stage 1 predictions for end-to-end evaluation.

## Phase 1.3 | Mixed-session eligibility

[D27](DECISIONS.md) records the owner's 5/2/0 example. The preview includes 23,951 BENIGN training flows from mixed sessions. Exclude these from anomaly fitting. No assignments frozen. Next exercise: decide how to handle a benign flow passed to Stage 2 by a false positive during evaluation.

## Phase 1.3 | Split feasibility preview

Run `uv run --locked python -m scripts.split_preview`. On 2,830,581 retained rows the read-only 60/10/15/15 group preview stratifies by day, original attack label and mixed status (seed 42). Train, calibration, validation and test contain 1,697,310 / 283,251 / 425,311 / 424,709 rows. All six families occur in each. Zero crossing groups or full-record fingerprints. SQL injection has only one test group. 1,834 of 2,007 Web Attack groups are mixed. Keep mixed groups intact with per-flow targets for supervised work and exclude them from normal-only fitting and calibration. A grouped comparison shares days across partitions and cannot prove future-day generalization. Temporal evaluation remains separate. No assignments persisted or models trained. Next exercise: identify which rows of a mixed training group are eligible for each branch.

## Phase 1.2 | D26 exclusions applied

Reconciled the archive and generated data/phase1/flows.parquet with 2,830,581 records. Excluded 36 Infiltration and 11 Heartbleed rows across all new experiment paths. Preserved the benign row sharing an affected group. Updated label mapping, scope guards, experiment inputs, cache signature, notebook scope note and count check. Previous results are historical. No retraining. Next exercise: verify session and fingerprint disjointness on the retained rows in Phase 1.3.

## Phase 1.2 | Label audit and proposed mapping

[Audit report](LABEL_AUDIT.md) · vigil/label_audit.py and tests/test_label_audit.py. Reconciled all eight CSVs with the accepted cache. Four mapping tests passed. Eight reporting families proposed. One Heartbleed group prevents session-disjoint known-class evaluation. No split, model or notebook changes. Next exercise: explain why splitting those eleven records by row would leak session information, then review the withheld-class proposal.

## Phase 1 | Architecture locked

[D25](DECISIONS.md) records the owner's choice. Updated ARCHITECTURE.md, PROJECT_BASELINE.md, AGENTS.md and ROADMAP.md. The current workbench still uses anomaly scoring. No training or inference changes. Next exercise: distinguish attacks flagged by either branch from attacks assigned the correct family. Verify joint misses and false alerts on a shared session-disjoint evaluation set.

## Phase 1 | Hybrid detection design

[D24](DECISIONS.md) adds a supervised research track. Checked data/sprint2/flows.parquet by label, day and session group. All 14 attack labels occur on a single day each. Heartbleed has 11 rows in one group. The existing normal-only training partition cannot train an attack classifier. Next exercise: design separate session-disjoint known-class and withheld-class experiments. No classifier trained or deployed.

## Phase 1 | CICIDS-2017 scope

[D23](DECISIONS.md) supersedes the immediate adapter exercise below. Updated the roadmap only for the current experiment scope. No detector changes. Next exercise: compare D-hybrid per-label recall with and without DoS Hulk to identify coverage gaps before adding features.

## Phase 1 | Source-independent flow design

[Decision D22](DECISIONS.md) records the architecture choice. Inspected vigil/mapping.py and vigil/workbench.py. Generic mapping covers duration and directional packet counts for the synthetic detector. D-hybrid still requires the CIC schema. Next exercise: distinguish missing reverse traffic measurements from observed zero packets, then compare units, direction and clock precision across candidate sources.

## Phase 1 | Window benchmark

Compared all four strategies against the previous-minute control in [the window report](WINDOW_BENCHMARK.md). Added vigil/windows.py and tests/test_windows.py and extracted the existing endpoint join in vigil/context.py. Fifteen measured runs, a minute-resolution control and 69 passing tests. No notebook or deployed model changes. The clock resolution prevents ranking sub-minute burst detection. Next exercise: explain why the 10-second window is empty and decide how to validate against a seconds-resolution capture.

## Phase 1 | Feature engineering review

Checked the frozen D-hybrid bundle against vigil/improve.py and vigil/context.py. The forest takes 30 fields. Only pair_starts and pair_ports directly adjust its score. Their training P99 values are 518 and 21. Keeping one validation flow fixed and varying synthetic preceding-minute history from 100 starts on one port to 100 starts on 50 ports changed the score from 0.38143 to 0.53768. This is a sensitivity check only. Seven improvement tests passed. No model or notebook changes.

Next exercise: predict how port diversity changes the alert decision and identify a benign explanation. Independent evaluation remains open.

## 21 December 2026 | Offline workbench release candidate

Implemented the [investigation workflow](../README.md) in vigil/workbench.py and web/. Added a synthetic CSV, API tests, scripts/demo.py, screenshot, recording and CI configuration. The application separates practice scoring from the optional D-hybrid bundle. SQLite retains reviews after restart. Labels and event time remain hidden during open independent reviews.

Verified 63 tests and the production UI build in an isolated checkout of the staged sources. Chromium completed the sample import, filter, verdict, simulation, reload and mobile-width check. The sample yielded 11 accepted rows, one rejection and five alerts. A separate local D-hybrid integration check accepted 1,500 Friday rows and produced 14 alerts. This is a plumbing check only. FastAPI reported a test-client deprecation and Vite warned about Lucide client directives. No Ollama runtime was present. Structured output and failure paths used fixtures. Live benchmarking, independent detector evaluation and owner review remain open.

After GitHub delivery, trace sample record 9 through the parser, threshold comparison and SQLite verdict. Record a takeaway in [the learning log](LEARNING_LOG.md).

## 21 December 2026 | Delivery sequence revised

[D20](DECISIONS.md) updates the [roadmap](ROADMAP.md) and PROJECT_BASELINE.md. Sprint 2.1 is the latest verified experiment. Next step is to test source-to-alert evidence and persistence across a restart with a safe fixture. No application changes or upload in this planning step. After delivery, trace that same alert with the owner before revisiting macro recall.

## 21 December 2026 | Temporal model improvement

[Report](SPRINT_2_1.md) · D19 · Added vigil/context.py, vigil/improve.py and tests/test_improve.py. Updated the single notebook and roadmap. Resumed after fixing integer context conversion. Completed 18 fits and 126 validation comparisons. D-hybrid reached 89.03% recall and 1.54% FPR on validation at seed 42. Reload verified. Historical Friday FPR reached 8.01%. All 295,260 alerts joined to their source records and matched the false positive count. All 59 tests passed, scoped Ruff checks passed and 37 notebook cells validated after execution. Artifacts remain local.

Next exercise: compare aggregate recall with 34.15% macro recall and review missed web and Bot flows. Obtain fresh evaluation data before deployment.

## 20 December 2026 | Temporal recall review

Reproduced the saved temporal predictions and verified the calibration quantile. See the post-run diagnostic in [Sprint 2](SPRINT_2.md). Validation-only threshold sensitivity confirmed high alert cost. No model or notebook changes. Next: compare candidates at matched validation FPR using development data only.

## 20 December 2026 | Sprint 2 offline results

[Experiment report](SPRINT_2.md) · [Executed notebook](../notebooks/01_data_exploration.ipynb)

Added vigil/splits.py, experiment.py, review.py and sprint2.py plus tests/test_sprint2.py and locked dependencies. Ran 20 configurations on 2,830,628 accepted records. Verified split purity, disjoint groups and record fingerprints, training-only statistics, reload equivalence, strict threshold handling, two source traces and all 42 earlier plus 10 new tests. Both holdouts exceeded the provisional 1% FPR target. The primary Friday recall was 0.01869%. A separate direct CSV check reproduced its confusion counts. D14–D17 were applied. D18 records run assumptions. No notebook copies, model deployment or remote push.

Next session: review the false-positive trace and the cost of selecting on FPR alone. The owner walkthrough, D11 semantics, multiple seeds, and independent evidence of improved detection remain open. Earlier entries below are historical.

## 20 December 2026 | Session grouping analysis

See [session sensitivity results](SESSION_TIMEOUT.md). Full local pass reproduced 2,830,628 valid records. The owner confirmed [D16](DECISIONS.md) for all protocols. Protocol-specific timeouts are deferred. Tuesday-only recount verified 430,451 eligible benign records before duplicate checks. The owner confirmed [D17](DECISIONS.md) for both experiments. Tuesday temporal allocation before duplicate checks: 430,451 calibration and 15,441 supplementary records (1,606 benign and 13,835 attack). Arithmetic verified against 445,892 records. Next: check group and duplicate disjointness including supplementary evaluation, verify training and calibration purity and keep discovery groups outside final evaluation. No notebook edits, split assignment or model runs.

## 20 December 2026 | Sprint 2 evaluation design

See [D15](DECISIONS.md). A read-only Polars check grouped eight archive members by filename day after the three-field validity filter. Benign / other totals: Monday 529903 / 0, Tuesday 432057 / 13835, Wednesday 440010 / 252672, Thursday 456737 / 2216, Friday 414275 / 288923. Totals match Sprint 1. No timestamp, cross-day group or split verification yet. No notebook edits or model runs. Next: define independent groups, count groups per label and lock holdouts before any tuning.

## 20 December 2026 | Sprint 2 feature selection

See [D14](DECISIONS.md). No notebook changes or model runs. Next exercise: design a fair comparison of the provisional 13, 15 and 18 features using separate development validation and a locked final test set. Discuss the false positive budget and rare-class recall before training.

## 20 December 2026 | Sprint 2 workspace cleanup

Verified the six original cells against the recovered notebook and kept a single 20-cell draft in notebooks/01_data_exploration.ipynb. Removed the failing workspace interpreter override. VS Code logged a successful project kernel launch. A separate offline nbclient run produced 50,000 rows and 13 provisional features. All 42 tests passed. Check any unsaved editor buffer before saving. No Sprint 2 push.

Discuss remaining Sprint 2 choices in chat. Update this same notebook once at sprint close, run it from a clean kernel and verify aggregate-only outputs. Next topic: distinguish feature redundancy from predictive value.
## 20 December 2026 | Sprint 2 feature exploration

Added Polars, NumPy, Matplotlib and Seaborn to pyproject.toml and uv.lock. Executed notebooks/01_data_exploration.ipynb via nbclient on all eight local members. Counts match Sprint 1. Of 75 numeric fields audited, eight were constant and two rate fields each had 2,867 nonfinite observations. Three charts rendered and 42 tests passed offline. The provisional screen retained 13 of 18 candidates on 50,000 Monday benign examples. D11 remains open. Keep discovery groups out of evaluation, check timing and flag units, then design grouped splits. No model fitting or split yet.

## 20 December 2026 | Sprint 2 notebook setup

Sprint 1 commit be61562 was pushed to private origin/main after the earlier SSH check. Added ipykernel and nbclient to the dev group and refreshed uv.lock. Installed VS Code Jupyter and registered Python (Vigil) locally. README documents setup and .gitignore excludes checkpoints. Executed notebooks/01_data_exploration.ipynb with nbclient from both project and notebook directories using Python 3.12.12. The fixture produced two accepted and two rejected records. All 42 tests passed offline. Kernel startup warned about unencrypted TCP. Only synthetic records were used. The VS Code kernel selection was not visually verified.

Next exercise: inspect rejection counts before exploring the real data. Feature selection and split design remain open.

VS Code originally opened the notebook without a workspace. Added .vscode/settings.json for the project interpreter and reopened the folder with the notebook. The Jupyter log confirmed the workspace and a separate nbclient run passed again.

## Earlier Sprint 2 readiness check

Sprint 1 checks still pass for the three-field contract. All 42 tests passed with `uv run --locked --offline pytest -q`. Verified the original ZIP exists and all eight report row counts match the summary (2,830,628 accepted, 288,717 rejected). No repeat archive import. Prepared the first local Sprint 1 commit. GitHub recognized the public key but SSH signing was unavailable. No configured remote or verified off-device backup.

Next exercise: prove that related records stay together across training, calibration and test splits. Fit preprocessing on training data only before training a baseline.


18 December 2026 · Sprint 1 · Asia/Jakarta

The active Git workspace contains a copy of the planning documents, a uv environment (Python 3.12.12), synthetic fixtures, an audit script and a provisional column mapping. The original planning folder remains unchanged.

## Sprint 1 verification

18 December 2026. The engineering checks for 17–19 December passed for the initial three-field contract in README.md. The archive runner in vigil/check_archive.py and the file importer share vigil/importer.py. Across eight local CSVs, 3,119,345 records yielded 2,830,628 accepted and 288,717 rejected. The 288,602 missing values and 115 negative durations matched the original audit. All rejection reports passed count and record reference checks. Strict UTF-8 failed for WebAttacks. Windows-1252 decoded it successfully. No raw data was added to Git.

All 42 tests passed in the existing environment and a fresh offline Python 3.12.12 environment using the lockfile. Alternate units, reordered fields and unknown units were tested with synthetic data. D11 and D12 remain open for the full feature list and a second real source. This run did not persist accepted records or train a model.

## Earlier evidence

- See the README for commands. The ZIP was read through EOF without extraction or CRC errors. Eight CSVs contain 85 columns each, with duplicate Fwd Header Length. No external checksum was verified.
- Excluding headers, 3,119,345 lines include 288,602 empty records in Thursday morning WebAttacks. Of 2,830,743 nonempty records, 2,827,761 positive durations agreed with the microsecond rate check, 2,867 were zero and 115 were negative.
- D11 remains open. Only duration (us to s) and forward/backward packet counts are proposed for this exercise. Zero durations need a separate rate policy. Negative durations should fail validation. D12 remains open. The seconds fixture is synthetic.
- Owner implemented duration conversion and initial flow checks in vigil/units.py and vigil/validation.py. Added tests/test_validation.py. At this stage, 23 tests passed with uv run --locked pytest -q. Both packet fields reject fractional values, strings, booleans and None before numeric comparisons.

- The owner added vigil/parser.py for three ordered fields in microseconds. Added four tests in tests/test_parser.py. All 27 tests passed with uv run --locked pytest -q. The owner then added a minimum length check. Four new boundary cases passed (31 tests total).

- Owner integrated dynamic positions and duration units in parse_flow. Updated tests/test_parser.py for the new signature, reordered columns and equivalent fixtures. All 33 tests passed. A separate local pass using csv.reader and CIC.preview on eight ZIP members (positions 7, 8, 9) accepted 2,830,628 rows and rejected 288,602 empty rows and 115 negative durations. Only three features were checked.

- Verified the owner’s initial vigil/importer.py against tests/fixtures/cic.csv. All four printed rows matched in order without the header. The existing 33 tests passed separately. The importer does not call parse_flow yet.

- Verified the corrected indentation in vigil/importer.py. The synthetic CIC fixture printed errors for records 4 and 5 followed by one summary (2 accepted, 2 rejected). The existing 33 tests passed separately.
- Verified the owner’s ten-error preview with tests/test_importer.py. All 38 tests passed, including 0, 9, 10, 11 and 15 rejections after 12 valid rows.
- Added isolated CSV logging tests and a unique report per import. All 38 tests passed. Two synthetic imports produced distinct reports with two rejections each. This first version logged the exception class.
- Integrated FlowValidationError across errors, validation, parser and importer. All 39 tests passed with uv run --locked pytest -q. Verified seven rejection codes and suppression of raw invalid fields. The CIC fixture produced NEGATIVE_DURATION and MISSING_REQUIRED_VALUE, with two accepted and two rejected.
## Next exercise

Explain environment isolation and record a takeaway in LEARNING_LOG.md. Plan disjoint data splits and training-only preprocessing. No training or inference has run.

## Session handoff template

- Date, contributor and milestone
- Files changed and reason
- Checks executed, exact results and skipped checks
- Open issues and dependencies
- Decision IDs affected
- Next exercise and expected evidence

Keep the current summary at the top. Append dated handoffs below it. Never copy raw flow records or secrets into this log.
