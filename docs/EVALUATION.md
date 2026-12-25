# Phase 1.10 · Frozen end-to-end evaluation

The grouped test partition is now evaluated. Treat these figures as a fixed benchmark. Further tuning on these results would require fresh independent evaluation. The session split includes similar capture conditions across partitions. This experiment cannot establish performance on future networks, unseen attacks or live traffic.

## Protocol

The [lock](evaluation_lock.json) pins the partition manifest, feature contract, three private joblib bundles and fusion policy before scoring. Verify all four partition hashes, then rebuild validation and test separately from the original archive using the frozen record keys. Compute history within each partition from completed prior minutes. Use saved training medians, transforms and cutoffs. Compare the full validation fusion summary against Phase 1.9 before scoring test.

Run binary and PCA on every flow. Route only binary positives to the family classifier, then apply the frozen combined rules. Score the independent family diagnostic separately on true attacks after routing. Its predictions do not influence alerts. All confusion matrices use true rows and predicted columns in the recorded order. The [aggregate report](evaluation_results.json) includes label counts, classifier probabilities summarized by metrics, family errors, fusion losses and queue counts.

For an audit replay with the exact trusted local artifacts and source archive, run from the repository root. Do not regenerate the lock to accommodate new models.

```sh
export POLARS_MAX_THREADS=4 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
uv run --locked python -m vigil.end_to_end
uv run --locked pytest -q
```

## Validation and test

Attack alerts exclude anomaly-only review. Queue counts include both, with each flow counted once. Family macro F1 gives each of the six families equal weight and includes errors from benign traffic for routed and final scores.

| Metric | Validation | Test |
| --- | ---: | ---: |
| binary fp | 566 | 540 |
| binary fn | 3 | 10 |
| binary recall | 99.9964% | 99.9881% |
| independent macro_f1 | 99.7624% | 99.6528% |
| routed macro_f1 | 93.9419% | 93.9409% |
| anomaly recall | 87.1059% | 83.9795% |
| anomaly macro | 45.3435% | 43.7666% |
| anomaly fpr | 1.8285% | 1.7790% |
| alerts tp | 83,446 | 83,711 |
| alerts fp | 373 | 348 |
| alerts fn | 3 | 19 |
| alerts tn | 341,489 | 340,631 |
| alerts precision | 99.5550% | 99.5860% |
| alerts recall | 99.9964% | 99.9773% |
| alerts f1 | 99.7752% | 99.7813% |
| alerts fpr | 0.1091% | 0.1021% |
| final_family macro_f1 | 95.6751% | 95.5221% |
| fusion bot_precision | 62.2318% | 62.1053% |
| fusion bot_recall | 100.0000% | 97.3597% |
| fusion lost | 0 | 9 |
| fusion recovered | 0 | 2 |
| fusion review_fp | 6,245 | 6,062 |
| queue fp | 6,618 | 6,410 |
| queue fn | 3 | 17 |
| queue recall | 99.9964% | 99.9797% |
| queue fpr | 1.9359% | 1.8799% |

## Findings

The validation replay matched Phase 1.9. On 424,709 test flows with 83,730 attacks, fusion suppressed 192 benign alerts and nine true attacks. The validation recall constraint failed to transfer. Those nine losses were four slowloris, two Bot, one Hulk, one web brute force and one XSS. Of 303 Bot flows, six missed the binary gate and two more were suppressed. Botnet precision improved from 52.01% to 62.11% on test while recall fell from 98.02% to 97.36%.

Of 83,711 attack alerts on true attacks, 83,697 had the correct family. Independent PCA review surfaced one DDoS and one PortScan missed by the gate and added 6,062 benign cases. Seventeen attacks remained outside both queues. No model or policy was adjusted. Any future revision needs a separate evaluation population.
