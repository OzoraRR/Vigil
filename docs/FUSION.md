# Phase 1.9 · Decision fusion

Run from the repository root after the [binary](BINARY.md), [family](FAMILY.md) and [anomaly](ANOMALY.md) experiments with trusted local bundles and the frozen feature cache.

```sh
export POLARS_MAX_THREADS=4 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
uv run --locked python -m vigil.fusion
uv run --locked pytest -q
```

The experiment writes data/phase1/fusion_v1/policy.json and [aggregate evidence](fusion_results.json). Use vigil.fusion.decide with the saved rules for later inference. Never tune on test. Keep the upstream label, scores and gate as evidence. A gated attack supported by the PCA flag always alerts under tuned rules. Every ungated PCA flag remains visible for review with no family assignment. The two queues are disjoint. No runtime UI integration.

## Validation comparison

FP counts benign attack alerts. Bot FP counts the benign subset labeled Botnet. Lost counts previously detected attacks suppressed by a rule. The gate row with independent reviews also measures the union workload. Agreement and global 0.5 are diagnostic controls only.

| Strategy | FP | Bot FP | Lost | Total benign queue | Cross-check lost |
| --- | ---: | ---: | ---: | ---: | ---: |
| gate | 566 | 270 | 0 | 6811 | – |
| agreement | 6 | 0 | 10757 | 6251 | – |
| global_05 | 182 | 3 | 89 | 6427 | – |
| binary | 517 | 270 | 0 | 6762 | 1 |
| confidence | 547 | 256 | 0 | 6792 | 2 |
| support | 377 | 177 | 0 | 6622 | 0 |
| combined | 373 | 175 | 0 | 6618 | 0 |

## Selection

Freeze all upstream decisions. On validation, tune separate floors by predicted family using binary probability alone, family confidence alone, binary plus PCA support, or all three. For each support cutoff, take the largest grid floors retaining every gated attack without a PCA flag. Minimize benign alerts and relax redundant floors. Reject candidates losing any detected attack in a five-fold session-group cross-check (seed 42, refitting fusion thresholds only). Rank survivors by benign Botnet alerts then total benign attack alerts. Prior upstream selection used this same validation set. This is a stability diagnostic, not independent evidence of future recall.

For a gated flow without a PCA flag the four entries in each saved rule are binary floor, family confidence floor, PCA support cutoff and fallback binary floor. Require both floors and either PCA support or fallback binary probability. Equality passes. For Botnet this requires confidence at least 0.999 and either reconstruction error at least 0.02 or binary probability at least 0.2. Support is a fusion input below the independent PCA flag threshold. Family confidence is conditional on attack.

Combined rules retain 83,446 detections and 83,429 correct family assignments. Botnet includes 290 true positives, 175 benign flows and one DDoS. The group cross-check yields 381 benign attack alerts with no additional misses. The final policy yields 373. Independent reviews add 6,245 benign flows with zero recovery. Total benign workload falls from 6,811 to 6,618. Three joint misses remain. Freeze the policy before Phase 1.10 and report both queues.
