# Phase 1.8 · Independent anomaly detector

## Reproduction

Build the [development features](FEATURE_SELECTION.md) and trusted [binary gate](BINARY.md) first. Regenerate private models and score caches under data/phase1/anomaly_v1 and the [aggregate grid](anomaly_results.json) from the repository root.

```sh
export POLARS_MAX_THREADS=4 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
uv run --locked python -m vigil.anomaly
uv run --locked pytest -q
```

Load detector.joblib only from a trusted local run. Use vigil.anomaly.predict on all eligible rows in the recorded feature order. Larger scores indicate greater deviation. Scores are not attack probabilities.

## Protocol

D17 pure sessions supply 1,338,835 training and 223,392 calibration flows. Use 60 selected features and training medians. Isolation Forest uses 64 trees and raw inputs. PCA uses mean squared reconstruction error and MiniBatch K-Means uses nearest center distance, both after log1p and training standardization. Seed 42 for randomized models. Expand the initial nine configurations with 16,384 samples per tree, 32 components and 256 or 512 clusters after initial validation.

For each configuration test 13 benign upper tail fractions from 0.01% to 2%. Use strict greater-than against the higher empirical quantile. Select on 425,311 validation flows by equal-family mean recall minus standalone FPR. Require the diagnostic union with the Phase 1.6 gate to flag at most 2% of benign validation flows. This experimental combined constraint is stricter than D31. Prefer fewer additional false positives on ties. Recovery of the three misses is diagnostic only. No fusion policy is set.

## Best eligible point per configuration

| Model | Calibration tail | Recall | Macro recall | FPR | Additional FP | Recovered |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| if_256 | 0.400% | 82.357% | 42.444% | 1.807% | 6179 | 0 |
| if_1024 | 0.300% | 84.784% | 43.953% | 1.741% | 5952 | 0 |
| if_4096 | 0.300% | 86.484% | 45.023% | 1.759% | 6013 | 0 |
| if_16384 | 0.200% | 86.526% | 44.970% | 1.628% | 5567 | 0 |
| pca_10 | 0.400% | 33.408% | 17.237% | 0.577% | 1973 | 0 |
| pca_25 | 0.500% | 71.857% | 38.961% | 1.741% | 5949 | 0 |
| pca_32 | 0.400% | 87.106% | 45.343% | 1.829% | 6245 | 0 |
| pca_40 | 0.750% | 39.231% | 17.405% | 1.475% | 5038 | 1 |
| km_16 | 0.100% | 34.531% | 18.026% | 1.606% | 5492 | 0 |
| km_64 | 0.500% | 67.378% | 32.601% | 1.804% | 6166 | 1 |
| km_128 | 0.500% | 50.848% | 23.177% | 1.803% | 6157 | 1 |
| km_256 | 0.400% | 38.626% | 18.445% | 1.754% | 5988 | 1 |
| km_512 | 0.750% | 50.668% | 26.128% | 1.769% | 6034 | 1 |

Selected PCA 32 at score > 0.0699615627527237. Calibration FPR 0.400% rose to 1.829% on validation. The diagnostic union adds 6,245 false positives to 566 with no extra attacks detected (1.9923% combined FPR). Keep the detector as independent evidence for Phase 1.9. Direct union brings no validation benefit here. The difference from Isolation Forest is small at a single seed.

The missed PortScan scored 0.06195 and the two SSH-Patator flows scored 0.01707 and 0.02129. No grid point recovered either SSH flow. The cheapest observed PortScan recovery used 512 clusters at distance > 7.260780334472656 (0.1% calibration tail), adding 2,768 false positives for 0.9752% combined FPR. This retrospective comparison does not establish a deployment threshold. Three misses cannot measure unseen attack detection. Validation shares campaign conditions across sessions. Test remains sealed.
