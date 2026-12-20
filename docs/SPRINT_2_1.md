# Temporal model improvement · 21 December 2026

D-hybrid improved validation recall by 33.06 percentage points over D-raw at seed 42. It caught 84,266 more attack flows at the cost of 1,999 additional false positives. Friday exceeded the provisional 2% FPR limit by roughly fourfold. Keep this candidate offline.

## Frozen results

| Partition and model | TP | FP | TN | FN | Recall | Precision | FPR |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Wed–Thu D-raw, original calibration | 142655 | 11846 | 884901 | 112233 | 55.97% | 92.33% | 1.32% |
| Wed–Thu D-hybrid | 226921 | 13845 | 882902 | 27967 | 89.03% | 94.25% | 1.54% |
| Friday D-hybrid, historical | 262076 | 33184 | 381091 | 26847 | 90.71% | 88.76% | 8.01% |

Friday was inspected in [Sprint 2](SPRINT_2.md). Selection used validation alone. No retuning followed Friday replay. The 80% recall and precision reference levels and 2% FPR ceiling are experimental. Only the ceiling constrained ranking. Friday produced 295,260 flagged flows, including about 80 false positives per thousand benign flows. Precision depends on the attack prevalence.

| Attack label | Flagged / total |
| --- | ---: |
| DoS Hulk | 218733 / 231073 |
| DoS GoldenEye | 6742 / 10293 |
| DoS Slowhttptest | 336 / 5499 |
| DoS slowloris | 1091 / 5796 |
| Heartbleed | 11 / 11 |
| Infiltration | 8 / 36 |
| Web brute force, SQL injection, XSS | 0 / 1507, 0 / 21, 0 / 652 |
| Friday DDoS | 124455 / 128027 |
| Friday PortScan | 137621 / 158930 |
| Friday Bot | 0 / 1966 |

Hulk accounts for 90.66% of validation attacks. Equal weighting across the nine attack labels gives only 34.15% validation recall. Eleven Heartbleed examples provide limited evidence.

## Selection

Reuse the Sprint 2 temporal split and 120-second sessions. Fit on Monday BENIGN (529,903), calibrate on Tuesday pure BENIGN groups (430,451), exclude Tuesday mixed groups, validate Wednesday–Thursday. Keep the grouped comparison in Sprint 2 unchanged. Compute training medians and missing indicators once per fit. Score with negative Isolation Forest score_samples. Use seeds 42, 123 and 2026 and calibration rates 0.1%, 0.5%, 1%, 1.5%, 2%, 3% and 5%. Flag strictly above the higher empirical quantile.

| Best eligible rate per candidate | Trees / samples | Rate | Mean recall | Worst FPR | Mean recall at matched FPR |
| --- | ---: | ---: | ---: | ---: | ---: |
| D-hybrid | 64 / 256 | 0.5% | 88.78% | 1.54% | 90.65% |
| Context only | 100 / 512 | 0.5% | 86.45% | 1.42% | 86.47% |
| D-context | 100 / 512 | 1.5% | 62.80% | 1.83% | 63.05% |
| D-deep | 100 / 1024 | 1.5% | 56.62% | 1.78% | 56.75% |
| D-raw | 64 / 256 | 1.5% | 56.53% | 1.79% | 56.71% |
| D-subspace (75% columns) | 100 / 512 | 1.5% | 56.33% | 1.80% | 56.68% |

Require all seeds at or below 2% validation FPR before rounding. Maximize mean recall, then worst recall, then minimize worst FPR. The 1% hybrid rate failed at 2.00324% on seed 42. Matched FPR uses validation benign quantiles near 2% for diagnosis only. Ties can reduce realized FPR.

Freeze seed 42 at 0.6850455397243772. Validation average precision reached 0.9520 and ROC AUC 0.9770. Batch scoring took 1.76 µs per row excluding context construction and I/O. Reload reproduced scores within 1e-12 and the same calibration threshold.

## Context and limitations

For a start at 10:03:25, use starts from 10:02:00 up to but excluding 10:03:00. Reset by day and partition. Missing buckets contribute zero. Temporary hashed endpoint and service keys support eight counts in vigil/context.py. D-context appends all eight to D. D-hybrid uses D-raw plus 0.15 times log1p of the larger normalized count for starts and distinct destination ports of the directed host pair. Divide each by its Monday 99th percentile floored at one. Six other context counts are retained for diagnostics only.

This reconstruction assumes start events are available promptly. Completed flow exports can arrive later. Timestamp precision, missing history and retrospective Tuesday group filtering can change the score. Evaluate on a fresh capture with realistic arrival times before operational use. Review benign bursts and missed classes separately.

## Reproduction

From the repository root with the original ZIP in Downloads or VIGIL_CSV_ZIP, first generate the Sprint 2 cache if absent. Use a fresh output path for each repeat.

```sh
uv run --locked python -m vigil.sprint2
uv run --locked python -m vigil.improve --out data/sprint21/r1
uv run --locked pytest -q
```

The [single notebook](../notebooks/01_data_exploration.ipynb) reads r1 aggregates. Keep selected.joblib, frozen.json, all scores, contexts, traces and alerts local. Only load trusted locally generated models.
