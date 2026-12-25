# Phase 1.3 · Frozen grouped split v1

D29 and D30 preserve D25. With the D26 dataset from `python -m vigil.label_audit`, run `uv run --locked python -m vigil.partition` from the root. The first run stages and verifies four local Parquet files and a SHA-256 manifest before publishing data/phase1/split_v1. Subsequent runs verify the existing files and fail on discrepancies. Preserve the original input and directory. No dataset is committed.

Allocate whole 120-second session groups within strata defined by capture day, original attack label (BENIGN for normal-only sessions) and mixed status. Sort strata and group IDs before seeded permutation (42). Assign whole groups by largest remainder per stratum. Percentages target groups, so flow counts vary.

| Fold | File | Group target | Sessions | BENIGN | ATTACK | Total |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 0 | train.parquet | 60% | 1,099,382 | 1,362,786 | 334,524 | 1,697,310 |
| 1 | calibration.parquet | 10% | 183,228 | 227,355 | 55,896 | 283,251 |
| 2 | validation.parquet | 15% | 274,848 | 341,862 | 83,449 | 425,311 |
| 3 | test.parquet | 15% | 274,841 | 340,979 | 83,730 | 424,709 |

All 2,830,581 rows reconciled, with no crossing session or full-record fingerprint. Every partition contains 12 attack labels plus BENIGN and all six families. The SQL injection test subset contains two flows from one session. Shared days and previously examined captures limit claims of independence. Keep the historical temporal protocol separate.

Use vigil.partition.fit_rows on a complete training or calibration partition. Binary uses all rows. Family uses attacks only. Normal-only fitting and calibration use 1,338,835 and 223,392 pure BENIGN rows respectively. Refit all components for this split. Do not reuse fitted historical models or their statistics. Keep feature histories partition-local and causal. Exclude targets, fold, group, source and identifiers from predictor columns.

Tune on validation. Reserve test for final evaluation after freezing models, thresholds and fusion. Report family performance on true attacks separately from end-to-end results using predicted routing. Count missed attacks and false alarms across all evaluation rows.
