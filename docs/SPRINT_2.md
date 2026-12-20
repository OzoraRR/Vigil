# Sprint 2 | Offline model evaluation

20 December 2026 · CICIDS-2017 · Single-seed baseline · **Not ready for operational use**

The full pipeline ran, but the temporal model missed 288,869 of 288,923 labeled Friday attacks. Its 12,543 false positives exceeded the nominal 1% false-positive budget. No deployment model is approved. The grouped comparison also missed the budget.

## Reproduce

From the repository root use Python 3.12 and the checked dependency versions in uv.lock. Set VIGIL_CSV_ZIP if the original GeneratedLabelledFlows.zip is outside Downloads. Keep the archive local. Run without Python optimization so assertions remain enabled.

```sh
uv sync --locked
uv run --locked pytest -q
uv run --locked python -m vigil.sprint2
```

The command performs a fresh run and prints its output directory. A first run creates data/sprint2. Further fresh runs use an isolated data/run-* directory. The [notebook](../notebooks/01_data_exploration.ipynb) runs EDA and by default reuses the original local reports when the archive digest, experiment module signature and scikit-learn version match. Set REBUILD to True to recompute within the notebook. Timings vary. This archive-specific workflow reads one member at a time and holds the feature matrix in RAM.

## Experiment protocol

[Decisions D14–D17](DECISIONS.md) cover feature selection by experiment, temporal versus stratified grouped evaluation, 120-second grouping and keeping mixed-label groups intact. The following choices are experimental defaults for this run.

- Input: eight files, 3,119,345 rows. Excluded 288,602 empty and 115 negative-duration records. Aggregates reproduce the Sprint 1 import. WebAttacks is decoded as Windows-1252. Preserve zero-duration flows.
- Group by a hash of the unordered address/port pair plus protocol. Sort starts within each key. A new group starts after a gap strictly above 120 seconds relative to the latest end. Time is approximate. Afternoon hours 1–5 were inferred, and Tuesday through Friday only have minute precision. See [sensitivity checks](SESSION_TIMEOUT.md).
- The 1,832,307 groups and full-record fingerprints were checked for cross-partition overlap within each scenario. This does not rule out campaign overlap across different endpoints. Repeated records were kept within one partition. Identical feature vectors alone do not establish duplicate records.
- All Monday observations, including the discovery sample, remain in training. Training and calibration accept only wholly BENIGN groups. Temporal validation uses Wednesday and Thursday. Friday is locked for primary testing. Tuesday attack-bearing groups are supplementary only.
- Grouped comparison: reserve Friday and Tuesday attack-bearing groups. Keep the same Monday and pure Tuesday assignments. Shuffle Wednesday/Thursday groups within label strata using seed 42. Allocate pure normal groups to train, calibration, validation and test in quarters. Allocate attack-bearing groups to validation and test in halves, with the extra group in test. If a group contains multiple attack classes, its highest sorted attack label sets the stratum. Original labels remain unchanged. Stratification targets groups, not row counts.
- The scenarios share observations and have different training populations and attack coverage. Their difference does not isolate a causal effect of the split strategy. Both selections were frozen before either test was scored.

## Feature contract

Ordered source mappings are in [splits.py](../vigil/splits.py). The experiment uses a strict allowlist in [experiment.py](../vigil/experiment.py). Filenames, addresses, ports, protocol, time, labels, group IDs, fingerprints and record numbers never enter the model.

| Set | Before indicators | Definition |
| --- | ---: | --- |
| A | 13 | Three validated features plus directional bytes, forward maximum and mean, both packet length deviations, mean and deviation of flow IAT, SYN and ACK |
| B | 15 | A plus FIN and PSH |
| C | 18 | B plus backward maximum, backward mean and maximum flow IAT, in candidate order |
| D | 30 | C plus two directional minima, overall length mean and deviation, directional IAT means and deviations, active/idle means, RST and URG |
| E | 20 | A plus total packets, total bytes, forward packet and byte fractions, bytes per packet, packets and bytes per second |

A was derived from a 50,000-row Monday sample with an absolute Spearman cutoff of 0.95 followed by a 13-column cap. It is not a verified reconstruction of the thesis table. D is a broader domain subset. The screening order matters.

Duration is converted from microseconds to seconds. Counts and lengths retain export values. Flag values and raw IAT/active/idle units still require extractor-level confirmation. Negative or nonfinite secondary values and undefined divisions become missing. Fit medians and the indicator mask only on training records. Reject all-missing training columns. The raw variant skips scaling. The log variant applies log1p after imputation, except to flags, fractions and indicators. E gained three indicators, bringing the input width to 23.

## Selection and results

Isolation Forest used 64 trees, 256 samples per tree, seed 42, all input columns and two fitting workers. Higher scores mean more unusual records. Use the negative of score_samples. For each candidate take the higher empirical 99th percentile of normal calibration scores. Only scores strictly above it are flagged.

Among candidates with validation FPR at most 1%, maximize recall, then prefer lower FPR, fewer input columns and identifier order. If none qualify, minimize excess FPR first. The budget is an experiment setting, not an agreed production SLA. Timings in validation.csv include preprocessing and fit/calibration or batch scoring respectively, not live request latency.

| Scenario | Candidate | Validation recall | Validation FPR | Calibration FPR |
|---|---|---:|---:|---:|
| temporal | A-raw | 1.139% | 1.397% | 1.000% |
| temporal | A-log | 2.301% | 1.344% | 1.000% |
| temporal | B-raw | 25.499% | 1.390% | 1.000% |
| temporal | B-log | 2.064% | 1.384% | 0.901% |
| temporal | C-raw | 55.030% | 1.438% | 1.000% |
| temporal | C-log | 3.431% | 1.051% | 0.865% |
| temporal | D-raw | 55.968% | 1.321% | 1.000% |
| temporal | D-log | 3.255% | 1.177% | 0.996% |
| temporal | E-raw | 0.066% | 1.401% | 1.000% |
| temporal | E-log | 2.731% | 0.956% | 0.985% |
| grouped | A-raw | 16.278% | 1.868% | 1.000% |
| grouped | A-log | 1.933% | 1.830% | 1.000% |
| grouped | B-raw | 28.250% | 1.804% | 1.000% |
| grouped | B-log | 1.900% | 1.611% | 0.968% |
| grouped | C-raw | 55.095% | 1.847% | 1.000% |
| grouped | C-log | 3.562% | 1.471% | 0.977% |
| grouped | D-raw | 55.961% | 1.718% | 1.000% |
| grouped | D-log | 3.193% | 1.666% | 0.996% |
| grouped | E-raw | 0.099% | 1.854% | 1.000% |
| grouped | E-log | 1.728% | 1.687% | 1.000% |

Only E-log met the temporal validation budget. D-raw had the highest temporal validation recall but exceeded that budget. No grouped candidate met it, so C-log is a fallback. No test score was used to switch candidates.

| Evaluation | Model | TP | FP | TN | FN | Recall | FPR | Precision | F1 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| temporal | E-log | 54 | 12543 | 401732 | 288869 | 0.0187% | 3.0277% | 0.4287% | 0.0358% |
| supplement | E-log | 0 | 0 | 1606 | 13835 | 0.0000% | 0.0000% | N/A | 0.0000% |
| grouped | C-log | 4582 | 3238 | 222819 | 123023 | 3.5908% | 1.4324% | 58.5934% | 6.7668% |

Friday recall is 54 / (54 + 288,869) = 0.01869%. Friday FPR is 12,543 / 414,275 = 3.02770%. Independent scoring directly from the three Friday members reproduced 43 Bot, 5 DDoS and 6 PortScan detections. The DDoS capture alone contributed 9,517 false positives. The Tuesday supplement triggered no alerts, so precision is undefined. The grouped test detected 11 of 11 Heartbleed records from one group. This is not evidence of generalization to other sessions.

## Evidence and artifacts

Local files in the output directory are excluded from Git. Treat them as private. Load only trusted, locally generated Joblib files.

| File | Contents |
|---|---|
| flows.parquet, source.sha256 | Validated source references, features, group membership, split IDs and archive fingerprint |
| partitions.csv | Group counts and class totals for each partition |
| validation.csv, choices.json | Twenty validation runs and frozen decisions |
| evaluation.csv, labels.csv | Confusion counts, rates and per-label coverage |
| temporal.joblib, grouped.joblib | Fitted model, ordered schema, units, preprocessing parameters, training percentiles, threshold and run metadata |
| *_alerts.parquet | Source member, record, group, score, threshold, margin and model identifier |
| trace.csv, *_example_evidence.csv | Recomputed score and local reference comparisons for the first test alert per scenario |
| complete.json | Local completion marker and cache compatibility metadata |

Both selected bundles reproduced 512 validation scores exactly after reload. The first temporal alert scored 0.665970 against 0.638984, a margin of 0.026986. The original annotation was BENIGN. This is a false positive relative to that annotation. The reference percentiles are descriptive, not causal evidence. Review code is in [review.py](../vigil/review.py).

## Remaining work

Investigate validation failures by traffic subgroup and repeat with multiple predeclared seeds. Consider an explicit recall floor before selecting another model. Use development partitions only for redesign and obtain new independent evaluation data before making fresh final-performance claims. No live capture, API or AI inference ran in Sprint 2.

## Post-run diagnostic | Temporal recall

The saved E-log model reproduced the original confusion counts. Its ROC AUC was 0.8831 on validation and 0.7954 on Friday. Friday median / 99th percentile scores were 0.450324 / 0.654287 for BENIGN, 0.522632 / 0.552619 for PortScan, 0.561023 / 0.628469 for DDoS and 0.464612 / 0.669553 for Bot. The fixed cutoff was 0.638984. The upper benign tail moved above the calibration cutoff. These are descriptive diagnostics, not new test selection criteria.

For sensitivity only, rescore temporal validation using the same E-log bundle and Tuesday calibration quantiles with method higher. No new threshold was deployed.

| Nominal FPR | Threshold | Validation FPR | Validation recall | FP |
|---:|---:|---:|---:|---:|
| 1% | 0.638984 | 0.956% | 2.731% | 8,574 |
| 2% | 0.634356 | 1.456% | 2.956% | 13,058 |
| 5% | 0.608511 | 3.502% | 5.293% | 31,407 |
| 10% | 0.576888 | 6.977% | 42.349% | 62,562 |
