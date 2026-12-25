# Phase 1.7 · Attack family classifier

Use the frozen session split, 24 ordered family features and training medians. Train on 334,524 true attacks and calibrate on all 55,896 calibration attacks. No resampling. The classifier estimates family conditional on attack. Its confidence cannot establish whether a flow is malicious.

## Reproduction

Build [feature tables](FEATURE_SELECTION.md) and the trusted local [binary gate](BINARY.md) first. The commands replace development artifacts under data/phase1/family_v1 and regenerate the [aggregate results](family_results.json).

```sh
export POLARS_MAX_THREADS=4 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
uv run --locked python -m vigil.family
uv run --locked pytest -q
```

Use family.joblib only from a trusted local run. Pass rows routed by the gate in contract order to vigil.family.predict. Probability columns follow model.classes_. Choose the highest probability. The anomaly branch remains independent.

## Selection and evaluation

- Reuse the six seed 42 configurations from Phase 1.6. Extra Trees and Random Forest use 48 balanced trees with paired maximum depth and minimum leaf size (24, 2) or (32, 1). Histogram gradient boosting uses 100 iterations with 31 or 63 leaves. After poor initial boosting results, add two runs with L2 regularization 2 and learning rate 0.05 together. The paired changes cannot isolate individual effects.
- Compare native, sigmoid and isotonic probabilities. Fit one mapping per class against all other families, normalize across classes and fall back to native probabilities for a zero sum. Select the lowest multiclass Brier score per model (sum of squared class errors averaged over attacks). Report log loss as well.
- Rank configurations by independent six-family macro F1 on 83,449 validation attacks, breaking ties by lower Brier. Separately score the fixed binary gate and family model on 425,311 validation flows. Include benign false positives and missed attacks in family errors. Exclude BENIGN from the macro average. Confusion matrices use true rows and predicted columns in the JSON label order.
- Test remains sealed. Validation informed tuning and feature selection. Small score differences at one seed do not demonstrate statistical superiority. Shared campaigns across folds and binary topology sensitivity limit transfer claims. No anomaly fusion or production deployment.

## Validation results

| Configuration | Mapping | Independent macro F1 | Routed macro F1 | Wrong family on routed attacks |
| --- | --- | ---: | ---: | ---: |
| extra_24 | isotonic | 99.7612% | 93.7542% | 19 |
| extra_32 | sigmoid | 99.7624% | 93.9419% | 17 |
| forest_24 | isotonic | 99.5093% | 93.7701% | 24 |
| forest_32 | isotonic | 99.5823% | 93.8409% | 22 |
| boost_31 | sigmoid | 11.6074% | 11.5588% | 45035 |
| boost_63 | isotonic | 33.7475% | 33.2677% | 35261 |
| boost_31_reg | raw | 99.6859% | 93.8998% | 18 |
| boost_63_reg | raw | 99.6859% | 93.8996% | 18 |

Selected extra_32 with sigmoid. Brier scores were 0.00061989 native, 0.00037857 sigmoid and 0.00038299 isotonic. The binary gate missed three independently correct attacks (two Brute Force and one Reconnaissance). Among routed attacks, 83,429 received the correct family and 17 the wrong family. All 566 false alarms acquired family labels. Of 561 Botnet predictions, 290 were Botnet, 270 benign and one DDoS. Botnet precision fell to 51.69% at 100% recall. Track these errors in fusion alongside anomaly recovery.
