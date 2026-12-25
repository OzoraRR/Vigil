# Offline inference · 1.0.0

Use the project root and a trusted, locally packaged bundle. See [reproduction](REPRODUCIBILITY.md). The API is internal to Python. The [live workbench](LIVE.md) uses these same inference components.

```python
from vigil.pipeline import VigilPipeline, read_csv, engineer
pipe = VigilPipeline.load()
results = pipe.analyze_csv("flows.csv", batch_size=65536)
print(results.group_by("decision").len())
# Optional single-row evidence in the context of the original file
frame = engineer(read_csv("flows.csv"))
evidence = pipe.explain(frame, 0)
```

## Input contract

Use one comma-delimited file with one header line. The 36 names in vigil.pipeline.COLUMNS must each appear once after trimming. Extra columns, including labels, are ignored. Keep exact spelling. Supply the 30 [source metrics](FEATURE_REGISTRY.md), Source IP, Destination IP, Source Port, Destination Port, Protocol (integer 0–255) and Timestamp. Use valid addresses and integer ports 0–65535. The file must already contain clean flow records. Invalid core rows fail the file. Sanitize before import. No live capture or automatic clock or unit inference.

Flow Duration uses microseconds and must be finite and nonnegative. Both packet counts must be finite nonnegative integers and their sum positive. Other invalid, nonfinite or negative numeric predictors and undefined ratios use saved training medians per model. PCA adds log1p and training standardization. Use CICIDS-2017 day/month/year hour:minute with optional seconds, July 3–7 only. The capture-specific parser interprets hours 1–5 as afternoon. Do not reuse this clock correction for arbitrary traffic.

Protocol and port indicators use the service lookup in vigil.phase_features. Source port bands start at 0, 1024 and 49152. Direction is a port heuristic. Scope distinguishes RFC1918, global and special addresses. Scope can encode capture topology. Raw addresses identify history groups and never enter model matrices. Completed prior clock minutes exclude the current minute. History resets daily and per file. Compute it before slicing batches. Memory therefore scales with the input. Splitting a capture across separate calls loses context.

## Results

flow_id starts at one in file order. Each row includes the ML version, binary decision and probability, binary threshold, gated family and conditional confidence, PCA score and strict threshold, anomaly flag, four applied [fusion floors](FUSION.md), decision and reason. Family fields and floors are null when the gate is negative. Family evidence can remain on suppressed rows. Do not count it as a final alert.

| Reason | Decision |
|---|---|
| BOTH_POSITIVE, FUSION_ACCEPTED | ATTACK_ALERT |
| PCA_ONLY | ANOMALY_REVIEW |
| NEITHER, FUSION_SUPPRESSED | UNFLAGGED |

The zero-based explain index refers to the engineered frame. PCA contributions are squared standardized residuals divided by 60. Their sum approximates the anomaly score to floating-point precision. They describe deviation and do not explain the causal origin of traffic. Preserve the independent-review lock in any UI integration.
