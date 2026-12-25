# Phase 1.6 · Binary gate

Use the [40 ordered inputs](FEATURE_SELECTION.md) and [frozen development partitions](PHASE1_SPLIT.md). The binary decision only routes flows to family classification. The parallel anomaly branch still sees every eligible flow.

## Reproduction

After building the Phase 1.4 feature cache, run from the repository root.

```sh
export POLARS_MAX_THREADS=4 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
uv run --locked python -m vigil.binary
uv run --locked pytest -q
```

The experiment regenerates [aggregate metrics](binary_results.json) and private files under data/phase1/binary_v1. Load only a trusted local gate.joblib. Pass its ordered matrix to vigil.binary.predict for probability and inclusive routing mask. The bundle contains training medians, model, ordered names, probability mapping and threshold. Reload verification checks every validation decision. No test evaluation or app replacement.

## Selection protocol

- Fit on 1,697,310 training flows with seed 42. Compare 48-tree balanced Extra Trees and Random Forest with paired (depth, minimum leaf size) settings (24, 2) and (32, 1). Compare 100 rounds of histogram gradient boosting with 31 or 63 leaves and no early stopping. This small search cannot separate the effects of paired changes.
- Fit sigmoid and isotonic mappings on all 283,251 calibration flows at observed frequencies. Include raw probabilities as a control. Round scores to ten decimals for stable ties. For each configuration minimize validation Brier score (mean squared probability error). Also report log loss.
- On 425,311 validation flows, sweep all distinct probabilities with inclusive comparison. Keep ties together. Require FPR at most 2%. Maximize mean detection recall across six equally weighted attack families minus FPR, then compare the six optimized configurations on that objective. One percentage point of macro recall offsets one percentage point of FPR. This experimental preference does not establish operational costs or a fusion budget.
- Validation has informed features, calibration choice, model and cutoff. Shared campaigns across disjoint sessions can inflate performance. Reserve test for Phase 1.10. Reassess on other networks before deployment.

## Grouped validation

| Model | Mapping | Threshold | Macro recall | FPR | FP | FN | Stress FPR |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| extra_24 | isotonic | 0.011627907 | 99.6545% | 0.2606% | 891 | 7 | 29.400% |
| extra_32 | isotonic | 0.0061538462 | 99.9993% | 0.2878% | 984 | 1 | 32.994% |
| forest_24 | isotonic | 0.0652173913 | 99.7373% | 0.1308% | 447 | 9 | 29.175% |
| forest_32 | isotonic | 0.0476190476 | 99.8514% | 0.1433% | 490 | 8 | 30.284% |
| boost_31 | isotonic | 0.0079051383 | 99.9913% | 0.3624% | 1239 | 2 | 26.122% |
| boost_63 | raw | 0.0179929678 | 99.9832% | 0.1656% | 566 | 3 | 23.536% |

Selected **boost_63** with raw and threshold **0.0179929678**. Detection recall was 99.99640% and precision was 99.32629%. At 0.5 the same mapping yielded 182 false positives and 92 missed attacks, with macro recall 95.2287%.

The measured FPR for benign private pairs was 0.1729%. The stress column forces both endpoints of all benign flows to private while leaving other inputs unchanged. It measures sensitivity to topology under an artificial intervention. It cannot forecast deployment FPR.

For boost_63, raw Brier was 0.00054629 versus 0.00055253 isotonic and 0.00062232 sigmoid. Raw also minimized log loss. Retain the identity mapping. The lower cutoff raises Botnet detection from 71.72% to 100%. The three missed attacks comprise two Brute Force flows and one Reconnaissance flow. Measure recovery independently in Phase 1.8.
