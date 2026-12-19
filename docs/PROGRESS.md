# Current progress
## 20 December 2026 | Sprint 2 readiness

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
