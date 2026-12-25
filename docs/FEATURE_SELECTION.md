# Phase 1.4–1.5 · Feature engineering and selection

## Scope and reproduction

The [grouped split](PHASE1_SPLIT.md) remains frozen. Selection uses the development partitions only. No test matrix was built. When reading endpoint columns from the original archive, join only by source and record in each eligible fold. The seed 42 historical D-hybrid experiment used another partition protocol and its scores are not directly comparable.

From the repository root with the original ZIP, locked environment and split_v1 present, run the following commands. They replace local development caches and regenerate the ordered feature report. No deployed model is replaced.

```sh
export POLARS_MAX_THREADS=4 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
uv run --locked python -m vigil.phase_features
for branch in binary family anomaly
do
  uv run --locked python -m vigil.selection "$branch"
  uv run --locked python -m vigil.confirm "$branch"
  uv run --locked python -m vigil.confirm "$branch" refine
done
uv run --locked python -m vigil.feature_report
uv run --locked pytest -q
```

Use [feature_sets.json](feature_sets.json) as the ordered input contract. See vigil.selected for a development-only loader. Only the selected predictor names enter model matrices. Refit medians on eligible training rows for each branch. Keep label, family, binary, group, fold, source, record, timestamp, raw addresses and port numbers out of predictors.

## Candidate inventory

| Group | Count | Contents |
| --- | ---: | --- |
| Original flow | 30 | Duration in seconds, directional packets and bytes, size and interval statistics, flags, active and idle values |
| Derived | 7 | Packet and byte totals, forward shares, mean bytes per packet, packets and bytes per second |
| Protocol and services | 25 | Four protocol indicators, 12 service hints, five direction hints, four source port bands |
| Address scope | 6 | Private, global or special at each endpoint |
| History | 30 | Ten measurements over each of 1, 5 and 10 complete clock minutes |

Service hints consider both endpoints and the protocol. Conflicting known services are ambiguous. Neither scope nor port proves host role or trust. No authoritative internal subnet inventory was provided. No internal/external ownership feature was inferred. Invalid, negative or nonfinite measurements are treated as missing. Undefined rates and shares use training medians. The 1,709 zero-duration training records, 320 calibration records and 437 validation records have undefined rates.

History counts prior starts per source, destination, directed pair and destination service. Distinct counts cover destination hosts and ports per source, sources per destination and ports per pair. Diversity divides by source starts, returning zero for empty histories. Exclude current-minute ties, cross-day and cross-fold observations. The anomaly branch recomputes training and calibration history using pure BENIGN sessions only. Validation history is label-blind. Offline start-time availability and differences in fold density may affect transfer to live traffic. No sub-minute order is inferred.

## Experimental method

- Screen 14 binary, 14 family and 15 anomaly configurations. For supervised screening use up to 80,000 BENIGN and 22,000 rows per attack subtype from training. Keep all eligible rows during confirmation, with class weighting and no oversampling. Remove training constants before ranking. Generate smaller sets from training-only tree impurity importance. Correlated variables can share importance.
- Use Extra Trees as a feature probe with 32 trees, balanced classes, maximum depth 24 and minimum leaf size 2. Use a fixed binary cutoff of 0.5. Supervised probabilities are uncalibrated. Evaluate family macro F1 on all true attacks, including those missed by the binary probe.
- Use Isolation Forest with 64 trees and 256 samples per tree. Threshold at the higher 99.5th percentile of pure BENIGN calibration scores with strict comparison. Bonus variants add the previous pair activity term from Sprint 2.1, with training references refitted.
- Confirm 10 binary, 10 family and 16 anomaly sets across seeds 42, 123 and 2026. Maximize mean recall across six families for binary and anomaly detection and macro F1 for family classification. The provisional 2% maximum validation FPR across seeds applies to both detectors. Among eligible scores within 0.2, 0.1 and 0.5 percentage points of the best binary, family and anomaly score respectively, prefer fewer inputs, then the strongest minimum score. These are engineering preferences, not statistical significance tests. Screening and ranking reuse validation and are exploratory.
- The 98 features are candidate measurements. The frozen lists apply to this grouped experiment. Hyperparameter search, probability calibration, decision fusion and final evaluation remain separate phases. Report per-subtype coverage since macros over families can hide small classes.

## Selected sets on grouped validation

Three-seed means and worst observed detector FPR. Times are median batch prediction microseconds per row on precomputed features. Resource timings can vary under concurrent workloads.

| Branch | Set | Inputs | Mean objective | Mean attack recall | Worst FPR | µs / row |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Binary | compact40 | 40 | 99.516% macro recall | 99.987% | 0.227% | 0.71 |
| Family | portable24 | 24 | 99.736% macro F1 | — | — | 0.97 |
| Anomaly | flow_time | 60 | 42.510% macro recall | 81.586% | 1.943% | 2.41 |

Training on the full eligible partitions used 1,697,310 binary rows, 334,524 family rows and 1,338,835 normal-only rows. Validation used 425,311 rows, including 83,449 true attacks for independent Stage 2 scoring. Maximum observed confirmation process RSS was about 2.85 GiB for binary, 1.38 GiB for family and 2.11 GiB for anomaly. These exclude feature generation and other processes.

- Binary uses training-ranked flow, derived, service and scope inputs. The 65-input network set reached 99.55% macro recall. The 40-input selection gives up about 0.03 percentage points. The best eligible 40-input service-only ranking without scope reached 84.28%. Five of six attack families exclusively use private endpoint pairs in validation. In a deliberately artificial stress check, setting only the scope indicators of every benign observation to private at both ends drove seed 42 FPR from 0.227% to 20.928%. On the actual private-pair benign subset FPR was 0.379%. The stress result measures dependence on topology, not expected deployment FPR.
- Family drops address scope and history. The 40-input network ranking reached about 99.79% macro F1. The smaller selection retained 99.74%. At seed 42, 83,429 true attacks were classified into the right family independently and 83,419 after the binary gate. Only three validation SQL injection examples exist. A correct web family prediction cannot establish subtype identification.
- Anomaly combines all 30 raw features and 30 history measurements. The previous-minute context-only model reached 45.04% macro recall but failed the ceiling at 3.02% FPR. The selected model missed all Botnet and Brute Force examples and reached only 0.10% mean Web Attack recall. Its mean recall is dominated by volume-heavy classes.

At seed 42 the binary probe missed 10 attacks (7 Bot, 1 PortScan, 1 SSH-Patator, 1 web brute force) and flagged 776 benign flows. The selected anomaly probe recovered zero of those misses and added 6,578 unique false positives. A naive union would produce 7,354 false alerts out of 341,862 benign flows (2.15%). This diagnostic does not set a fusion rule. At Phase 1.8 measure incremental recovery at a fixed combined false alarm budget. Keep the architecture fixed.

These results are specific to the observed days, synthetic capture environment and proxy estimators. Session isolation still allows the same campaigns in multiple folds. Do not infer detection of novel attacks or compare these numbers directly with the historical Friday replay.
