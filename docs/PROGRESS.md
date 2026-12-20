# Current progress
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
